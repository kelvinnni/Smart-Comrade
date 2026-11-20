"""
Manual smoke test for the outbound email pipeline (Gmail SMTP).

Run from the backend/ directory with the venv active:

    python scripts/test_email_otp.py jumaerick298@gmail.com

What it does:
  1. Prints the resolved email settings (password masked).
  2. Probes the SMTP server: TCP connect, EHLO, STARTTLS, login.
  3. Sends a plain-text test message through the provider layer.
  4. Sends a real OTP email using `send_otp_email`, the exact function
     the registration / resend-OTP endpoints call.

The provider is forced to "smtp" for the run (unless --provider is
given) so a local `.env` set to EMAIL_PROVIDER=console can still be
tested against the real Gmail server.

Exit code 0 only when every step succeeds.
"""
from __future__ import annotations

import argparse
import os
import smtplib
import ssl
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# `settings` loads `.env` relative to the process CWD, so anchor it on
# backend/ no matter where this script is launched from.
os.chdir(BACKEND_DIR)

from app.core.config import settings  # noqa: E402
from app.core.providers import get_email_provider  # noqa: E402
from app.core.providers.email_provider import EmailError  # noqa: E402
from app.core.security import generate_otp  # noqa: E402


def _mask(secret: str | None) -> str:
    if not secret:
        return "(not set)"
    if len(secret) <= 4:
        return "*" * len(secret)
    return f"{secret[:2]}{'*' * (len(secret) - 4)}{secret[-2:]}"


def print_settings() -> None:
    print("─" * 62)
    print("Resolved email configuration")
    print("─" * 62)
    print(f"  EMAIL_PROVIDER : {settings.EMAIL_PROVIDER}")
    print(f"  SMTP_HOST      : {settings.SMTP_HOST or '(not set)'}")
    print(f"  SMTP_PORT      : {settings.SMTP_PORT}")
    print(f"  SMTP_USER      : {settings.SMTP_USER or '(not set)'}")
    print(f"  SMTP_PASSWORD  : {_mask(settings.SMTP_PASSWORD)}")
    print(f"  SMTP_FROM      : {settings.SMTP_FROM}")
    print(f"  SMTP_USE_TLS   : {settings.SMTP_USE_TLS}")
    print(f"  SMTP_USE_SSL   : {settings.SMTP_USE_SSL}")
    print("─" * 62)


def probe_smtp() -> bool:
    """Open a real SMTP session and authenticate, without sending mail."""
    print("\n[1/3] SMTP handshake + login")
    if not settings.SMTP_HOST:
        print("  FAIL: SMTP_HOST is not configured")
        return False

    try:
        context = ssl.create_default_context()
        if settings.SMTP_USE_SSL:
            server = smtplib.SMTP_SSL(
                settings.SMTP_HOST, settings.SMTP_PORT,
                context=context, timeout=20,
            )
        else:
            server = smtplib.SMTP(
                settings.SMTP_HOST, settings.SMTP_PORT, timeout=20
            )

        with server:
            code, banner = server.ehlo()
            print(f"  EHLO            → {code} {banner.decode(errors='replace')}")
            if not settings.SMTP_USE_SSL and settings.SMTP_USE_TLS:
                code, msg = server.starttls(context=context)
                print(f"  STARTTLS        → {code} {msg.decode(errors='replace')}")
                server.ehlo()
            if settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD or "")
                print(f"  AUTH LOGIN      → OK ({settings.SMTP_USER})")
            print("  RESULT          : PASS")
        return True
    except smtplib.SMTPAuthenticationError as exc:
        print(f"  AUTH FAILED     : {exc.smtp_code} {exc.smtp_error!r}")
        print("  Hint: Gmail needs a 16-character App Password, not the")
        print("        account password, and 2-Step Verification must be on.")
        return False
    except Exception as exc:  # noqa: BLE001 - surface any transport failure
        print(f"  CONNECT FAILED  : {type(exc).__name__}: {exc}")
        return False


def send_plain(recipient: str) -> bool:
    print("\n[2/3] Sending plain test message through the provider layer")
    subject = "Smart Comrade — SMTP test"
    text_body = (
        "This is a test message from the Smart Comrade backend.\n\n"
        f"Provider : {settings.EMAIL_PROVIDER}\n"
        f"From     : {settings.SMTP_FROM}\n\n"
        "If you are reading this, outbound email is working."
    )
    html_body = f"""
    <html><body style="font-family: Arial, sans-serif; color: #0d0f17;">
      <div style="max-width: 480px; margin: 0 auto; padding: 24px;">
        <h2 style="color: #00d4c8;">Smart Comrade</h2>
        <p>This is a test message from the Smart Comrade backend.</p>
        <ul style="color: #6b7280; font-size: 13px;">
          <li>Provider: {settings.EMAIL_PROVIDER}</li>
          <li>From: {settings.SMTP_FROM}</li>
        </ul>
        <p>If you are reading this, outbound email is working.</p>
      </div>
    </body></html>
    """
    try:
        get_email_provider().send(
            to=recipient,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )
        print(f"  ACCEPTED by server for {recipient}")
        print("  RESULT          : PASS")
        return True
    except EmailError as exc:
        print(f"  FAILED          : {exc.message}")
        return False
    except Exception as exc:  # noqa: BLE001
        print(f"  FAILED          : {type(exc).__name__}: {exc}")
        return False


def send_otp(recipient: str) -> bool:
    print("\n[3/3] Sending a real OTP email via send_otp_email()")
    from app.core.notifications import send_otp_email

    otp = generate_otp()
    ok = send_otp_email(recipient, otp, purpose="registration")
    if ok:
        print(f"  OTP generated   : {otp}")
        print(f"  ACCEPTED        : {recipient}")
        print("  RESULT          : PASS")
    else:
        print("  RESULT          : FAIL (see log above)")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipient", help="Destination email address")
    parser.add_argument(
        "--provider",
        default="smtp",
        choices=["smtp", "console"],
        help="Force a provider for this run (default: smtp)",
    )
    parser.add_argument(
        "--probe-only",
        action="store_true",
        help="Only run the SMTP handshake/login check",
    )
    args = parser.parse_args()

    settings.EMAIL_PROVIDER = args.provider
    get_email_provider.cache_clear()

    print_settings()

    if not probe_smtp():
        print("\nSMTP login failed — not attempting to send.")
        return 1

    if args.probe_only:
        return 0

    plain_ok = send_plain(args.recipient)
    otp_ok = send_otp(args.recipient)

    print("\n" + "─" * 62)
    print(f"Plain message : {'PASS' if plain_ok else 'FAIL'}")
    print(f"OTP message   : {'PASS' if otp_ok else 'FAIL'}")
    print("─" * 62)
    return 0 if (plain_ok and otp_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
