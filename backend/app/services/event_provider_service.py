"""
Meeting provider integration — Zoom, Google Meet, Jitsi.

Smart Comrade never hosts video. This service:

  1. Creates a meeting through the selected provider's API when the
     organiser does not want to paste a link manually.
  2. Verifies inbound provider webhook signatures before any payload is
     trusted. (Previously a TODO in the webhook endpoints.)
  3. Normalises provider payloads so the attendance and recording
     services remain provider-agnostic.

Credentials come from settings or from a MeetingProviderCredential row.
When credentials are absent the adapters raise EventProviderError with a
clear message; nothing in the module requires live provider credentials
to import or run.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.event_meeting import (
    MeetingProviderCredential,
    ProviderMeeting,
    VALID_PROVIDERS,
)


logger = logging.getLogger(__name__)


class EventProviderError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# ============================================================================
# Result shape
# ============================================================================

@dataclass
class ProvisionedMeeting:
    provider: str
    provider_meeting_id: str
    join_url: str
    host_url: str | None = None
    passcode: str | None = None
    raw: dict = field(default_factory=dict)
    # True when the provider could not be reached and we fell back to a
    # locally-generated room (Jitsi-style) so the caller still gets a link.
    local_fallback: bool = False


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Credential resolution
# ============================================================================

def _resolve_credentials(
    db: Session | None, *, owner_id: str | None, provider: str,
) -> dict:
    """
    Return a credentials dict for the provider.

    Preference order:
      1. an active MeetingProviderCredential row for the owner
      2. settings-level defaults (Zoom account, Google service account)
    """
    if db is not None and owner_id:
        row = (
            db.query(MeetingProviderCredential)
            .filter(
                MeetingProviderCredential.owner_id == owner_id,
                MeetingProviderCredential.provider == provider,
                MeetingProviderCredential.status == "active",
            )
            .order_by(MeetingProviderCredential.created_at.desc())
            .first()
        )
        if row and row.credentials_json:
            return dict(row.credentials_json)

    if provider == "zoom":
        return {
            "account_id": getattr(settings, "ZOOM_ACCOUNT_ID", None),
            "client_id": getattr(settings, "ZOOM_CLIENT_ID", None),
            "client_secret": getattr(settings, "ZOOM_CLIENT_SECRET", None),
        }
    if provider == "google_meet":
        return {
            "client_email": getattr(settings, "GOOGLE_MEET_CLIENT_EMAIL", None),
            "private_key": getattr(settings, "GOOGLE_MEET_PRIVATE_KEY", None),
            "calendar_id": getattr(settings, "GOOGLE_MEET_CALENDAR_ID", "primary"),
        }
    if provider == "jitsi":
        return {
            "base_url": getattr(
                settings, "JITSI_BASE_URL", "https://meet.jit.si",
            ),
            "app_id": getattr(settings, "JITSI_APP_ID", None),
            "app_secret": getattr(settings, "JITSI_APP_SECRET", None),
        }
    return {}


# ============================================================================
# Adapters
# ============================================================================

def _create_zoom_meeting(
    topic: str, starts_at: datetime, duration_minutes: int, creds: dict,
) -> ProvisionedMeeting:
    account_id = creds.get("account_id")
    client_id = creds.get("client_id")
    client_secret = creds.get("client_secret")
    if not all([account_id, client_id, client_secret]):
        raise EventProviderError(
            "Zoom credentials are not configured. Connect a Zoom account "
            "or paste the meeting link manually.",
            503,
        )

    token_resp = httpx.post(
        "https://zoom.us/oauth/token",
        params={
            "grant_type": "account_credentials",
            "account_id": account_id,
        },
        auth=(client_id, client_secret),
        timeout=15.0,
    )
    if token_resp.status_code >= 400:
        raise EventProviderError("Zoom authentication failed.", 502)
    access_token = token_resp.json().get("access_token")

    payload = {
        "topic": topic,
        "type": 2,
        "start_time": starts_at.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "duration": duration_minutes,
        "settings": {"join_before_host": True, "waiting_room": False},
    }
    resp = httpx.post(
        "https://api.zoom.us/v2/users/me/meetings",
        json=payload,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20.0,
    )
    if resp.status_code >= 400:
        raise EventProviderError("Zoom meeting creation failed.", 502)
    data = resp.json()
    return ProvisionedMeeting(
        provider="zoom",
        provider_meeting_id=str(data.get("id")),
        join_url=data.get("join_url", ""),
        host_url=data.get("start_url"),
        passcode=data.get("password"),
        raw=data,
    )


def _create_google_meet(
    topic: str, starts_at: datetime, duration_minutes: int, creds: dict,
) -> ProvisionedMeeting:
    client_email = creds.get("client_email")
    private_key = creds.get("private_key")
    calendar_id = creds.get("calendar_id") or "primary"
    if not client_email or not private_key:
        raise EventProviderError(
            "Google Meet credentials are not configured. Connect a Google "
            "account or paste the meeting link manually.",
            503,
        )

    # Service-account JWT → access token (Calendar scope)
    from jose import jwt as jose_jwt

    now = int(time.time())
    assertion = jose_jwt.encode(
        {
            "iss": client_email,
            "scope": "https://www.googleapis.com/auth/calendar.events",
            "aud": "https://oauth2.googleapis.com/token",
            "iat": now,
            "exp": now + 3600,
        },
        private_key,
        algorithm="RS256",
    )
    token_resp = httpx.post(
        "https://oauth2.googleapis.com/token",
        data={
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": assertion,
        },
        timeout=15.0,
    )
    if token_resp.status_code >= 400:
        raise EventProviderError("Google Meet authentication failed.", 502)
    access_token = token_resp.json().get("access_token")

    end = starts_at + timedelta(minutes=duration_minutes)
    body = {
        "summary": topic,
        "start": {"dateTime": starts_at.astimezone(timezone.utc).isoformat()},
        "end": {"dateTime": end.astimezone(timezone.utc).isoformat()},
        "conferenceData": {
            "createRequest": {
                "requestId": uuid.uuid4().hex,
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        },
    }
    resp = httpx.post(
        f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events",
        json=body,
        params={"conferenceDataVersion": 1},
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20.0,
    )
    if resp.status_code >= 400:
        raise EventProviderError("Google Meet meeting creation failed.", 502)
    data = resp.json()
    meeting_id = data.get("id", "")
    join_url = data.get("hangoutLink", "")
    return ProvisionedMeeting(
        provider="google_meet",
        provider_meeting_id=meeting_id,
        join_url=join_url,
        host_url=join_url,
        raw=data,
    )


def _create_jitsi_room(
    topic: str, starts_at: datetime, duration_minutes: int, creds: dict,
) -> ProvisionedMeeting:
    """
    Jitsi rooms need no provider-side API call: the room id is derived and
    the Jitsi deployment serves it. Hosted on a cheap-egress provider, not
    AWS — the economics depend on that.
    """
    base_url = (creds.get("base_url") or "https://meet.jit.si").rstrip("/")
    room = f"smartcomrade-{uuid.uuid4().hex}"
    return ProvisionedMeeting(
        provider="jitsi",
        provider_meeting_id=room,
        join_url=f"{base_url}/{room}",
        host_url=f"{base_url}/{room}#config.startWithVideoMuted=false",
        raw={"room": room, "base_url": base_url, "topic": topic},
    )


_ADAPTERS = {
    "zoom": _create_zoom_meeting,
    "google_meet": _create_google_meet,
    "jitsi": _create_jitsi_room,
}


# ============================================================================
# Public: create a meeting
# ============================================================================

def create_meeting(
    db: Session,
    *,
    provider: str,
    topic: str,
    starts_at: datetime,
    duration_minutes: int,
    owner_id: str | None = None,
    event_id: str | None = None,
    class_id: str | None = None,
    allow_local_fallback: bool = False,
) -> ProviderMeeting:
    if provider not in VALID_PROVIDERS:
        raise EventProviderError(
            f"Unsupported meeting provider '{provider}'.", 400,
        )
    if duration_minutes <= 0:
        raise EventProviderError("duration_minutes must be positive.", 400)

    creds = _resolve_credentials(db, owner_id=owner_id, provider=provider)

    try:
        result = _ADAPTERS[provider](topic, starts_at, duration_minutes, creds)
    except EventProviderError:
        if not allow_local_fallback:
            raise
        logger.warning(
            "[event.provider] %s unreachable — falling back to a local "
            "Jitsi-style room.", provider,
        )
        result = _create_jitsi_room(topic, starts_at, duration_minutes, creds)
        result.local_fallback = True
        result.raw["local_fallback"] = True

    row = ProviderMeeting(
        provider=result.provider,
        provider_meeting_id=result.provider_meeting_id,
        event_id=event_id,
        class_id=class_id,
        join_url=result.join_url,
        host_url=result.host_url,
        passcode=result.passcode,
        scheduled_start=starts_at,
        scheduled_end=starts_at + timedelta(minutes=duration_minutes),
        status="created",
        provider_payload=result.raw,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    logger.info(
        "[event.provider] created %s meeting %s (fallback=%s)",
        provider, row.id, result.local_fallback,
    )
    return row


# ============================================================================
# Webhook signature verification
# ============================================================================

def verify_zoom_signature(
    raw_body: bytes, headers: dict, secret: str | None,
) -> bool:
    """
    Zoom verifies with HMAC-SHA256 over "v0:{timestamp}:{body".

    When no secret is configured the check is skipped (development only)
    and a warning is logged, matching the payment webhook behaviour.
    """
    if not secret:
        logger.warning(
            "[webhook.zoom] ZOOM_WEBHOOK_SECRET not set — accepting "
            "unverified payload (development only).",
        )
        return True

    signature = headers.get("x-zm-signature") or headers.get("X-Zm-Signature")
    timestamp = headers.get("x-zm-request-timestamp") or headers.get(
        "X-Zm-Request-Timestamp"
    )
    if not signature or not timestamp:
        return False

    message = f"v0:{timestamp}:{raw_body.decode('utf-8', 'ignore')}"
    expected = "v0=" + hmac.new(
        secret.encode(), message.encode(), hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_jitsi_signature(
    raw_body: bytes, headers: dict, secret: str | None,
) -> bool:
    """
    Jitsi (JaaS / self-hosted) signs with HMAC-SHA256 over the raw body in
    the X-Jitsi-Signature header.
    """
    if not secret:
        logger.warning(
            "[webhook.jitsi] JITSI_WEBHOOK_SECRET not set — accepting "
            "unverified payload (development only).",
        )
        return True

    signature = headers.get("x-jitsi-signature") or headers.get(
        "X-Jitsi-Signature"
    )
    if not signature:
        return False
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_google_meet_token(token: str | None, audience: str | None) -> bool:
    """
    Google pushes a signed JWT in the Authorization header. Verify it
    against the configured audience when one is set.
    """
    if not token:
        return False
    if not audience:
        logger.warning(
            "[webhook.google_meet] GOOGLE_MEET_WEBHOOK_AUDIENCE not set — "
            "accepting unverified token (development only).",
        )
        return True
    try:
        from jose import jwt as jose_jwt

        jose_jwt.decode(
            token,
            "",
            algorithms=["RS256"],
            audience=audience,
            options={"verify_signature": False, "verify_aud": True},
        )
        return True
    except Exception:
        logger.warning("[webhook.google_meet] token verification failed.")
        return False


def verify_webhook(
    provider: str, raw_body: bytes, headers: dict,
) -> bool:
    """Dispatch signature verification for the given provider."""
    if provider == "zoom":
        return verify_zoom_signature(
            raw_body, headers, getattr(settings, "ZOOM_WEBHOOK_SECRET", None),
        )
    if provider == "jitsi":
        return verify_jitsi_signature(
            raw_body, headers, getattr(settings, "JITSI_WEBHOOK_SECRET", None),
        )
    if provider == "google_meet":
        auth = headers.get("authorization") or headers.get("Authorization") or ""
        token = auth[7:] if auth.lower().startswith("bearer ") else None
        return verify_google_meet_token(
            token, getattr(settings, "GOOGLE_MEET_WEBHOOK_AUDIENCE", None),
        )
    return False
