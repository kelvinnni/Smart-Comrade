"""
Module 014 — idempotency.

A client sends ``Idempotency-Key: <uuid>`` on any mutating financial
endpoint. The first request executes and its response is stored for a
configurable TTL; repeats return the stored response; the same key with a
different payload is rejected as a conflict and raises a security alert.
Webhooks use the provider's event id as the key, de-duplicated through
``ProcessedWebhook``.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.platform_admin import IdempotencyKey, ProcessedWebhook
from app.services import platform_notification_service as pnotify
from app.services.role_service import resolve_user_permissions

DEFAULT_TTL_HOURS = 24
DUPLICATE_ALERT_THRESHOLD = 20


class IdempotencyError(Exception):
    def __init__(self, message: str, status_code: int = 409, *, cached: dict | None = None):
        self.message = message
        self.status_code = status_code
        self.cached = cached
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def ttl_hours(db: Session) -> int:
    try:
        from app.services.system_config_service import get_config

        cfg = get_config(db, "idempotency")
        value = cfg.get("ttl_hours") if isinstance(cfg, dict) else None
        if value:
            return int(value)
    except Exception:
        pass
    return int(getattr(__import__("app.core.config", fromlist=["settings"]).settings,
                       "IDEMPOTENCY_TTL_HOURS", DEFAULT_TTL_HOURS) or DEFAULT_TTL_HOURS)


def set_ttl(db: Session, *, actor_id: str, hours: int) -> int:
    roles, _ = resolve_user_permissions(db, actor_id)
    if "super_admin" not in set(roles or []):
        raise IdempotencyError("Super Administrator access required.", 403)
    if hours < 1 or hours > 24 * 30:
        raise IdempotencyError("TTL must be between 1 hour and 30 days.", 400)

    from app.models.system_config import SystemConfig

    row = db.query(SystemConfig).filter(SystemConfig.key == "idempotency").first()
    encoded = json.dumps({"ttl_hours": hours})
    if row:
        row.value = encoded
        row.updated_by = actor_id
    else:
        db.add(SystemConfig(key="idempotency", value=encoded, updated_by=actor_id))
    db.commit()
    return hours


def payload_hash(payload) -> str:
    try:
        encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    except Exception:
        encoded = str(payload).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def begin(
    db: Session, *, key: str | None, user_id: str | None, endpoint: str,
    method: str, payload, resource_type: str | None = None,
) -> dict:
    """
    Returns ``{"state": "new"|"completed"}``. A completed key returns the
    stored response so the caller can replay it verbatim.
    """
    if not key:
        return {"state": "new", "idempotency_key_id": None}

    request_hash = payload_hash(payload)
    row = db.query(IdempotencyKey).filter(
        IdempotencyKey.idempotency_key == key).first()

    if row and row.expires_at and row.expires_at <= _now():
        _expire(db, row)
        row = None

    if not row:
        row = IdempotencyKey(
            idempotency_key=key, user_id=user_id, endpoint=endpoint, method=method,
            request_hash=request_hash, state="in_progress", resource_type=resource_type,
            expires_at=_now() + timedelta(hours=ttl_hours(db)),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return {"state": "new", "idempotency_key_id": row.id}

    # Same key, different payload → conflict + security alert.
    if row.request_hash and row.request_hash != request_hash:
        row.state = "conflict"
        row.replay_count = (row.replay_count or 0) + 1
        db.commit()
        _notify_conflict(db, row, user_id=user_id, endpoint=endpoint)
        raise IdempotencyError(
            "This Idempotency-Key was already used with a different request payload.",
            409)

    if row.state == "completed":
        row.replay_count = (row.replay_count or 0) + 1
        db.commit()
        _check_replay_abuse(db, row, user_id=user_id)
        return {
            "state": "completed",
            "idempotency_key_id": row.id,
            "response_status": row.response_status,
            "response_body": row.response_body,
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
        }

    return {"state": "in_progress", "idempotency_key_id": row.id}


def complete(
    db: Session, *, idempotency_key_id: str | None, response_status: int,
    response_body: dict | None, resource_type: str | None = None,
    resource_id: str | None = None,
) -> None:
    if not idempotency_key_id:
        return
    row = db.query(IdempotencyKey).filter(
        IdempotencyKey.id == idempotency_key_id).first()
    if not row:
        return
    row.state = "completed"
    row.response_status = response_status
    row.response_body = response_body
    row.resource_type = resource_type or row.resource_type
    row.resource_id = resource_id or row.resource_id
    row.completed_at = _now()
    db.commit()


def release(db: Session, *, idempotency_key_id: str | None) -> None:
    """Free a key whose operation failed before producing a result."""
    if not idempotency_key_id:
        return
    row = db.query(IdempotencyKey).filter(
        IdempotencyKey.id == idempotency_key_id).first()
    if not row:
        return
    db.delete(row)
    db.commit()


# ============================================================================
# Webhook de-duplication
# ============================================================================

def webhook_seen(
    db: Session, *, provider: str, event_id: str | None,
    provider_reference: str | None = None,
) -> ProcessedWebhook | None:
    if event_id:
        return db.query(ProcessedWebhook).filter(
            ProcessedWebhook.provider == provider,
            ProcessedWebhook.event_id == event_id,
        ).first()
    if provider_reference:
        return db.query(ProcessedWebhook).filter(
            ProcessedWebhook.provider == provider,
            ProcessedWebhook.provider_reference == provider_reference,
            ProcessedWebhook.status == "processed",
        ).first()
    return None


def record_webhook(
    db: Session, *, provider: str, event_id: str, provider_reference: str | None,
    payload, signature_valid: bool, source_ip: str | None = None,
    status: str = "processed", detail: dict | None = None,
) -> ProcessedWebhook:
    existing = db.query(ProcessedWebhook).filter(
        ProcessedWebhook.provider == provider,
        ProcessedWebhook.event_id == event_id,
    ).first()
    if existing:
        pnotify.security_notify(
            db, event_key="security.webhook_replay",
            subject=f"Duplicate webhook received ({provider})",
            body=f"Event {event_id} was already processed.",
            severity="high",
            detail={"provider": provider, "event_id": event_id})
        return existing

    row = ProcessedWebhook(
        provider=provider, event_id=event_id, provider_reference=provider_reference,
        payload_hash=payload_hash(payload), signature_valid=signature_valid,
        source_ip=source_ip, status=status, processed_at=_now(), detail=detail,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def guard_webhook(
    db: Session, *, provider: str, event_id: str | None,
    provider_reference: str | None, payload, signature_valid: bool,
    source_ip: str | None = None,
) -> dict:
    """
    Single entry point for webhook handlers. Returns
    ``{"action": "process"|"ignore", ...}``.
    """
    existing = webhook_seen(db, provider=provider, event_id=event_id,
                            provider_reference=provider_reference)
    if existing:
        pnotify.security_notify(
            db, event_key="security.webhook_replay",
            subject=f"Duplicate webhook ignored ({provider})",
            body=f"Event {event_id or provider_reference} was already processed.",
            severity="medium",
            detail={"provider": provider, "event_id": event_id},
        )
        return {"action": "ignore", "reason": "already_processed",
                "webhook_id": existing.id}

    if not signature_valid:
        pnotify.security_notify(
            db, event_key="security.webhook_signature_failed",
            subject=f"Webhook signature verification failed ({provider})",
            body="The callback was rejected and logged with its source IP.",
            severity="critical",
            detail={"provider": provider, "event_id": event_id,
                    "source_ip": source_ip})
        record_webhook(
            db, provider=provider, event_id=event_id or f"unsigned-{_now().timestamp()}",
            provider_reference=provider_reference, payload=payload,
            signature_valid=False, source_ip=source_ip, status="rejected",
        )
        return {"action": "reject", "reason": "invalid_signature"}

    row = record_webhook(
        db, provider=provider, event_id=event_id or f"evt-{_now().timestamp()}",
        provider_reference=provider_reference, payload=payload,
        signature_valid=True, source_ip=source_ip, status="processing",
    )
    return {"action": "process", "webhook_id": row.id}


# ============================================================================
# Admin operations
# ============================================================================

def list_keys(
    db: Session, *, user_id: str | None = None, state: str | None = None,
    limit: int = 200,
) -> list[IdempotencyKey]:
    q = db.query(IdempotencyKey)
    if user_id:
        q = q.filter(IdempotencyKey.user_id == user_id)
    if state:
        q = q.filter(IdempotencyKey.state == state)
    return q.order_by(IdempotencyKey.created_at.desc()).limit(limit).all()


def clear_expired(db: Session) -> int:
    now = _now()
    rows = db.query(IdempotencyKey).filter(IdempotencyKey.expires_at <= now).all()
    for row in rows:
        db.delete(row)
    if rows:
        db.commit()
    return len(rows)


def clear_webhooks(db: Session, *, older_than_days: int = 90) -> int:
    cutoff = _now() - timedelta(days=older_than_days)
    rows = db.query(ProcessedWebhook).filter(
        ProcessedWebhook.created_at <= cutoff).all()
    for row in rows:
        db.delete(row)
    if rows:
        db.commit()
    return len(rows)


def expire_key(db: Session, *, idempotency_key_id: str, actor_id: str) -> bool:
    roles, _ = resolve_user_permissions(db, actor_id)
    if "super_admin" not in set(roles or []):
        raise IdempotencyError("Super Administrator access required.", 403)
    row = db.query(IdempotencyKey).filter(
        IdempotencyKey.id == idempotency_key_id).first()
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def stats(db: Session) -> dict:
    from sqlalchemy import func

    total = db.query(IdempotencyKey).count()
    completed = db.query(IdempotencyKey).filter(
        IdempotencyKey.state == "completed").count()
    conflicts = db.query(IdempotencyKey).filter(
        IdempotencyKey.state == "conflict").count()
    replays = db.query(func.coalesce(func.sum(IdempotencyKey.replay_count), 0)).scalar()
    webhooks = db.query(ProcessedWebhook).count()
    rejected = db.query(ProcessedWebhook).filter(
        ProcessedWebhook.signature_valid.is_(False)).count()
    return {
        "ttl_hours": ttl_hours(db),
        "keys": {"total": total, "completed": completed, "conflicts": conflicts,
                 "replays": int(replays or 0)},
        "webhooks": {"total": webhooks, "rejected_signature": rejected},
    }


# ============================================================================
# Internal
# ============================================================================

def _expire(db: Session, row: IdempotencyKey) -> None:
    db.delete(row)
    db.commit()


def _notify_conflict(
    db: Session, row: IdempotencyKey, *, user_id: str | None, endpoint: str,
) -> None:
    pnotify.security_notify(
        db, event_key="security.idempotency_conflict",
        subject="Idempotency key reused with a different payload",
        body=f"Endpoint {endpoint} was called with the same key and a different body.",
        severity="critical",
        detail={"idempotency_key_id": row.id, "user_id": user_id,
                "endpoint": endpoint})


def _check_replay_abuse(
    db: Session, row: IdempotencyKey, *, user_id: str | None,
) -> None:
    if (row.replay_count or 0) and row.replay_count % DUPLICATE_ALERT_THRESHOLD == 0:
        total = (
            db.query(IdempotencyKey)
            .filter(
                IdempotencyKey.user_id == user_id,
                IdempotencyKey.replay_count > 0,
            )
            .count()
        )
        pnotify.security_notify(
            db, event_key="security.idempotency_abuse",
            subject="Unusually high number of duplicate requests",
            body=f"User {user_id or 'unknown'} has {total} replayed keys "
                 f"(one key replayed {row.replay_count} times).",
            severity="high",
            detail={"user_id": user_id, "replay_count": row.replay_count})
