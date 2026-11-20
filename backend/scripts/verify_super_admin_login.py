"""
End-to-end check of the Super Admin login chain:

    password -> 2FA challenge (OTP) -> verify OTP -> bearer session -> /auth/me

Usage (from the `backend` directory, with the API running):

    python scripts/verify_super_admin_login.py --email a@b.com --password "x" \
        --base-url http://127.0.0.1:8001

Exits non-zero on the first failed step.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request


def _decode(raw: bytes) -> dict:
    text = raw.decode() or "{}"
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw": text}


def post(base_url: str, path: str, payload: dict) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, _decode(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, _decode(exc.read())


def get(base_url: str, path: str, token: str) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"{base_url}{path}",
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, _decode(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, _decode(exc.read())


def run(base_url: str, email: str, password: str) -> int:
    status, body = post(base_url, "/auth/login", {"email": email, "password": password})
    print(f"1. login            -> {status}")
    if status != 202 or not body.get("requires_2fa"):
        print(f"   FAILED: {body}")
        return 1

    otp = body.get("dev_otp")
    temp_token = body.get("temp_token")
    print(f"2. OTP delivered    -> {'yes (dev echo)' if otp else 'by email only'}")
    if not otp:
        print("   Set ENVIRONMENT=development and DEBUG=True to echo the code.")
        return 1

    status, body = post(
        base_url,
        "/auth/2fa/verify-login",
        {"temp_token": temp_token, "code": otp},
    )
    print(f"3. verify OTP       -> {status}")
    token = body.get("access_token")
    if status != 200 or not token:
        print(f"   FAILED: {body}")
        return 1

    print(f"   redirect_to      -> {body.get('redirect_to')}")
    print(f"   hub              -> {body.get('hub')}")
    print(f"   roles/type       -> {body['user'].get('user_type')}")

    status, body = get(base_url, "/auth/me", token)
    print(f"4. authenticated me -> {status} ({body.get('email')})")
    if status != 200:
        print(f"   FAILED: {body}")
        return 1

    status, body = get(base_url, "/admin/config", token)
    print(f"5. super-admin gate -> {status}")
    if status != 200:
        print(f"   FAILED: {body}")
        return 1

    print("\nOK — password, OTP, session and super-admin authorization all work.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the super admin login chain.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    return run(args.base_url, args.email, args.password)


if __name__ == "__main__":
    sys.exit(main())
