"""
Module 014 — environment configuration.

Provider credentials, callback URLs, shortcodes, passkeys and webhook
secrets live in the database (encrypted at rest), not only in ``.env``.
Every entry carries a 30-day review cycle; high-risk secrets can be
rotated on a shorter cycle and blocked when stale.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.platform_admin import (
    CONFIG_REVIEW_DAYS, ENVIRONMENTS, HIGH_RISK_SECRET_KEYS, EnvironmentConfig,
)
from app.services import encryption_service as crypto
from app.services import platform_notification_service as pnotify
from app.services.role_service import resolve_user_permissions


class EnvironmentConfigError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _assert_super_admin(db: Session, user_id: str) -> None:
    roles, _ = resolve_user_permissions(db, user_id)
    if "super_admin" not in set(roles or []):
        pnotify.security_notify(
            db, event_key="security.unauthorised_config_attempt",
            subject="Unauthorised environment configuration attempt",
            body=f"User {user_id} attempted to change environment configuration.",
            severity="critical", detail={"user_id": user_id},
        )
        raise EnvironmentConfigError("Super Administrator access required.", 403)


# ============================================================================
# Reads
# ============================================================================

def get_config(
    db: Session, config_key: str, *, environment: str = "production",
    scope_id: str | None = None, decrypt: bool = False,
    actor_id: str | None = None,
) -> dict:
    row = _lookup(db, config_key, environment=environment, scope_id=scope_id)
    if not row:
        return {"config_key": config_key, "environment": environment, "value": None,
                "exists": False, "is_secret": False}
    return _view(db, row, decrypt=decrypt, actor_id=actor_id)


def get_value(
    db: Session, config_key: str, *, environment: str = "production",
    scope_id: str | None = None, actor_id: str | None = None,
) -> str | None:
    row = _lookup(db, config_key, environment=environment, scope_id=scope_id)
    if not row:
        return None
    if row.is_secret and row.value_encrypted:
        return crypto.decrypt_secret(
            db, secret_id=None, ciphertext=row.value_encrypted,
            encrypted_dek=row.encrypted_dek, actor_id=actor_id,
            purpose=f"config:{config_key}")["plaintext"]
    return row.value_plain


def resolve_provider_credentials(
    db: Session, provider: str, *, environment: str = "production",
    keys: list[str] | None = None, actor_id: str | None = None,
) -> dict:
    """
    Used by ``payment_provider_service`` and the meeting providers to read
    credentials from the database rather than direct settings access.
    """
    q = db.query(EnvironmentConfig).filter(
        EnvironmentConfig.provider == provider,
        EnvironmentConfig.environment == environment,
        EnvironmentConfig.status == "active",
        EnvironmentConfig.deleted_at.is_(None),
    )
    if keys:
        q = q.filter(EnvironmentConfig.config_key.in_(keys))
    out: dict[str, str | None] = {}
    for row in q.all():
        _assert_not_blocked(db, row)
        if row.is_secret and row.value_encrypted:
            out[row.config_key] = crypto.decrypt_secret(
                db, secret_id=None, ciphertext=row.value_encrypted,
                encrypted_dek=row.encrypted_dek, actor_id=actor_id,
                purpose=f"provider:{provider}")["plaintext"]
        else:
            out[row.config_key] = row.value_plain
    return out


def list_configs(
    db: Session, *, environment: str | None = None, provider: str | None = None,
    include_deleted: bool = False,
) -> list[dict]:
    q = db.query(EnvironmentConfig)
    if environment:
        q = q.filter(EnvironmentConfig.environment == environment)
    if provider:
        q = q.filter(EnvironmentConfig.provider == provider)
    if not include_deleted:
        q = q.filter(EnvironmentConfig.deleted_at.is_(None))
    return [_view(db, row, decrypt=False) for row in q.order_by(
        EnvironmentConfig.environment, EnvironmentConfig.config_key).all()]


# ============================================================================
# Writes (Super Admin only, step-up enforced at the API layer)
# ============================================================================

def upsert_config(
    db: Session, *, actor_id: str, config_key: str, value: str,
    environment: str = "production", provider: str | None = None,
    is_secret: bool = True, scope_type: str | None = None,
    scope_id: str | None = None, rotation_days: int | None = None,
) -> EnvironmentConfig:
    _assert_super_admin(db, actor_id)
    if environment not in ENVIRONMENTS:
        raise EnvironmentConfigError(f"Unknown environment '{environment}'.", 400)

    is_high_risk = config_key in HIGH_RISK_SECRET_KEYS or bool(
        any(k in config_key for k in ("secret", "passkey", "password", "token")))
    if is_high_risk and not is_secret:
        raise EnvironmentConfigError(
            "High-risk credentials must be stored as secrets.", 400)

    row = _lookup(db, config_key, environment=environment, scope_id=scope_id)
    payload: dict | None = None
    if is_secret:
        payload = crypto.encrypt_secret(
            db, owner_type="environment_config", owner_id=scope_id or environment,
            field_name=config_key, plaintext=value, actor_id=actor_id)

    if row:
        old_provider = row.provider
        row.provider = provider or row.provider
        row.is_secret = is_secret
        row.is_high_risk = is_high_risk
        row.updated_by = actor_id
        if is_secret and payload:
            row.value_encrypted = payload["ciphertext"]
            row.encrypted_dek = payload["encrypted_dek"]
            row.encryption_key_id = payload["key_id"]
            row.value_plain = None
        else:
            row.value_plain = value
            row.value_encrypted = None
            row.encrypted_dek = None
        row.status = "active"
        if rotation_days:
            row.rotation_days = rotation_days
        _reset_review(row)
    else:
        row = EnvironmentConfig(
            environment=environment, config_key=config_key, provider=provider,
            value_plain=None if is_secret else value,
            value_encrypted=payload["ciphertext"] if payload else None,
            encrypted_dek=payload["encrypted_dek"] if payload else None,
            encryption_key_id=payload["key_id"] if payload else None,
            is_secret=is_secret, is_high_risk=is_high_risk,
            scope_type=scope_type, scope_id=scope_id, status="active",
            review_days=CONFIG_REVIEW_DAYS, rotation_days=rotation_days,
            created_by=actor_id, updated_by=actor_id,
        )
        _reset_review(row, new=True)
        db.add(row)
    db.commit()
    db.refresh(row)

    _audit(db, actor_id=actor_id, action="environment_config.changed", row=row)
    pnotify.security_notify(
        db, event_key="security.environment_config_changed",
        subject=f"Environment configuration changed: {config_key}",
        body=f"Environment: {environment}. Provider: {row.provider or 'n/a'}.",
        severity="critical",
        detail={"config_key": config_key, "environment": environment,
                "id": row.id, "is_high_risk": is_high_risk},
    )
    return row


def rotate_config(
    db: Session, *, config_id: str, actor_id: str, new_value: str,
    reason: str | None = None,
) -> EnvironmentConfig:
    _assert_super_admin(db, actor_id)
    row = _require(db, config_id)

    payload = crypto.encrypt_secret(
        db, owner_type="environment_config", owner_id=row.id,
        field_name=row.config_key, plaintext=new_value, actor_id=actor_id)
    row.value_encrypted = payload["ciphertext"]
    row.encrypted_dek = payload["encrypted_dek"]
    row.encryption_key_id = payload["key_id"]
    row.value_plain = None
    row.is_secret = True
    row.last_rotated_at = _now()
    row.status = "active"
    _reset_review(row)
    db.commit()
    db.refresh(row)

    _audit(db, actor_id=actor_id, action="environment_config.rotated", row=row,
           reason=reason)
    pnotify.security_notify(
        db, event_key="security.environment_secret_rotated",
        subject=f"Secret rotated: {row.config_key}",
        body=reason or f"Rotated for {row.environment}.",
        severity="critical", detail={"config_key": row.config_key, "id": row.id},
    )
    return row


def soft_delete_config(
    db: Session, *, config_id: str, actor_id: str, reason: str,
) -> EnvironmentConfig:
    _assert_super_admin(db, actor_id)
    row = _require(db, config_id)
    row.status = "inactive"
    row.deleted_at = _now()
    row.deleted_by = actor_id
    row.delete_reason = reason
    db.commit()
    db.refresh(row)
    _audit(db, actor_id=actor_id, action="environment_config.soft_deleted",
           row=row, reason=reason)
    pnotify.security_notify(
        db, event_key="security.financial_config_change",
        subject=f"Environment configuration deactivated: {row.config_key}",
        body=reason, severity="critical", detail={"id": row.id})
    return row


# ============================================================================
# 30-day review and rotation
# ============================================================================

def mark_reviewed(db: Session, *, config_id: str, actor_id: str) -> EnvironmentConfig:
    _assert_super_admin(db, actor_id)
    row = _require(db, config_id)
    _reset_review(row)
    db.commit()
    db.refresh(row)
    return row


def review_due(db: Session) -> list[dict]:
    now = _now()
    rows = (
        db.query(EnvironmentConfig)
        .filter(
            EnvironmentConfig.deleted_at.is_(None),
            EnvironmentConfig.status == "active",
            EnvironmentConfig.next_review_at.isnot(None),
            EnvironmentConfig.next_review_at <= now,
        )
        .all()
    )
    return [_view(db, r, decrypt=False) for r in rows]


def run_review_cycle(db: Session) -> dict:
    """
    Scheduled job: notify the Super Administrator about configurations
    whose 30-day review or rotation window has elapsed, and mark expired
    high-risk secrets as blocked.
    """
    now = _now()
    due = review_due(db)
    if due:
        pnotify.security_notify(
            db, event_key="security.config_review_due",
            subject=f"{len(due)} environment configuration(s) due for review",
            body="The 30-day review cycle has elapsed. Review or rotate them.",
            severity="warning", detail={"count": len(due)})

    blocked = 0
    for row in db.query(EnvironmentConfig).filter(
        EnvironmentConfig.deleted_at.is_(None),
        EnvironmentConfig.status == "active",
        EnvironmentConfig.is_high_risk.is_(True),
        EnvironmentConfig.rotation_days.isnot(None),
    ).all():
        anchor = row.last_rotated_at or row.last_reviewed_at or row.created_at
        if anchor and anchor + timedelta(days=row.rotation_days or 30) <= now:
            row.status = "expired"
            blocked += 1
            pnotify.security_notify(
                db, event_key="security.environment_secret_expired",
                subject=f"High-risk secret expired: {row.config_key}",
                body="Use of this credential is blocked until it is rotated.",
                severity="critical", detail={"id": row.id})
    if blocked:
        db.commit()
    return {"review_due": len(due), "blocked": blocked}


def _assert_not_blocked(db: Session, row: EnvironmentConfig) -> None:
    if row.status == "expired":
        pnotify.security_notify(
            db, event_key="security.environment_secret_expired",
            subject=f"Blocked use of expired secret: {row.config_key}",
            body="An expired high-risk credential was requested.",
            severity="critical", detail={"id": row.id})
        raise EnvironmentConfigError(
            f"The credential '{row.config_key}' has expired and must be rotated.", 409)


def detect_sandbox_in_production(db: Session, environment: str) -> list[dict]:
    """
    A sandbox credential appearing in a production row is a security
    event, not a configuration convenience.
    """
    if environment != "production":
        return []
    rows = db.query(EnvironmentConfig).filter(
        EnvironmentConfig.environment == "production",
        EnvironmentConfig.deleted_at.is_(None),
    ).all()
    offenders = [
        _view(db, r, decrypt=False) for r in rows
        if (r.config_key or "").startswith("sandbox_")
    ]
    if offenders:
        pnotify.security_notify(
            db, event_key="security.sandbox_credential_in_production",
            subject="Sandbox credential detected in production",
            body=f"{len(offenders)} production config row(s) look like sandbox values.",
            severity="critical", detail={"configs": [o["config_key"] for o in offenders]})
    return offenders


# ============================================================================
# Helpers
# ============================================================================

def _lookup(
    db: Session, config_key: str, *, environment: str = "production",
    scope_id: str | None = None,
) -> EnvironmentConfig | None:
    q = db.query(EnvironmentConfig).filter(
        EnvironmentConfig.config_key == config_key,
        EnvironmentConfig.environment == environment,
        EnvironmentConfig.deleted_at.is_(None),
    )
    if scope_id:
        scoped = q.filter(EnvironmentConfig.scope_id == scope_id).first()
        if scoped:
            return scoped
    return q.filter(EnvironmentConfig.scope_id.is_(None)).first()


def _view(
    db: Session, row: EnvironmentConfig, *, decrypt: bool, actor_id: str | None = None,
) -> dict:
    value = None
    if decrypt:
        if row.is_secret and row.value_encrypted:
            value = crypto.decrypt_secret(
                db, secret_id=None, ciphertext=row.value_encrypted,
                encrypted_dek=row.encrypted_dek, actor_id=actor_id,
                purpose=f"config:{row.config_key}")["plaintext"]
        else:
            value = row.value_plain
    else:
        value = "***" if row.is_secret and row.value_encrypted else row.value_plain

    return {
        "id": row.id,
        "environment": row.environment,
        "config_key": row.config_key,
        "provider": row.provider,
        "value": value,
        "is_secret": row.is_secret,
        "is_high_risk": row.is_high_risk,
        "scope_type": row.scope_type,
        "scope_id": row.scope_id,
        "status": row.status,
        "review_days": row.review_days,
        "rotation_days": row.rotation_days,
        "last_reviewed_at": row.last_reviewed_at,
        "last_rotated_at": row.last_rotated_at,
        "next_review_at": row.next_review_at,
    }


def _reset_review(row: EnvironmentConfig, new: bool = False) -> None:
    row.last_reviewed_at = row.last_reviewed_at if not new else _now()
    row.last_reviewed_at = _now()
    row.next_review_at = _now() + timedelta(days=row.review_days or CONFIG_REVIEW_DAYS)


def _require(db: Session, config_id: str) -> EnvironmentConfig:
    row = db.query(EnvironmentConfig).filter(EnvironmentConfig.id == config_id).first()
    if not row:
        raise EnvironmentConfigError("Environment configuration not found.", 404)
    return row


def _audit(db: Session, *, actor_id: str, action: str, row: EnvironmentConfig,
           reason: str | None = None) -> None:
    from app.services.admin_audit_service import log_admin_action

    log_admin_action(
        db, actor_id=actor_id, action=action, target_type="environment_config",
        target_id=row.id, new_value=row.config_key, reason=reason,
    )
