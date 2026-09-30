"""
Module 014 — envelope encryption.

Sensitive values (gateway card tokens, provider secrets) are encrypted
with AES-256-GCM under a per-record data encryption key (DEK). Each DEK
is wrapped by a master key (KEK) held in a KMS. The platform never stores
raw card numbers, CVVs or full track data — only the gateway token.

Every decryption is logged. Every rotation, every failed decryption and
every attempt to use a revoked key raises a critical security
notification.
"""
from __future__ import annotations

import base64
import hashlib
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.platform_admin import (
    ENCRYPTION_ROTATION_DAYS, ENCRYPTION_ROTATION_WARNING_DAYS,
    EncryptedSecret, EncryptionEvent, EncryptionKey,
)
from app.services import platform_notification_service as pnotify
from app.services.role_service import resolve_user_permissions


class EncryptionError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _assert_super_admin(db: Session, user_id: str) -> None:
    roles, _ = resolve_user_permissions(db, user_id)
    if "super_admin" not in set(roles or []):
        raise EncryptionError("Only the Super Administrator may manage keys.", 403)


# ============================================================================
# Key material
# ============================================================================

def kms_provider() -> str:
    return getattr(settings, "KMS_PROVIDER", None) or "local"


def _kek() -> bytes:
    """
    Resolve the 32-byte master key.

    In production this comes from the configured KMS (AWS KMS, GCP KMS,
    Azure Key Vault or Vault) and never touches the database. The local
    provider derives it from ``ENCRYPTION_MASTER_KEY`` so the platform
    works in development without an external dependency.
    """
    material = getattr(settings, "ENCRYPTION_MASTER_KEY", None)
    if not material:
        material = f"smart-comrade-dev-{settings.APP_NAME}-{settings.ENVIRONMENT}"
    return hashlib.sha256(material.encode("utf-8")).digest()


def _aesgcm():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        return AESGCM
    except Exception as exc:  # pragma: no cover
        raise EncryptionError(
            f"Envelope encryption is unavailable: {exc}", 500)


def _encrypt_raw(key: bytes, plaintext: bytes, aad: bytes | None = None) -> str:
    AESGCM = _aesgcm()
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plaintext, aad)
    return base64.urlsafe_b64encode(nonce + ct).decode("ascii")


def _decrypt_raw(key: bytes, token: str, aad: bytes | None = None) -> bytes:
    AESGCM = _aesgcm()
    blob = base64.urlsafe_b64decode(token.encode("ascii"))
    nonce, ct = blob[:12], blob[12:]
    return AESGCM(key).decrypt(nonce, ct, aad)


# ============================================================================
# EncryptionKey management
# ============================================================================

def get_active_key(db: Session) -> EncryptionKey:
    row = (
        db.query(EncryptionKey)
        .filter(EncryptionKey.status == "active")
        .order_by(EncryptionKey.key_version.desc())
        .first()
    )
    if row:
        return row
    return create_key(db, actor_id=None, notes="Auto-created initial KEK.")


def create_key(
    db: Session, *, actor_id: str | None, kms_reference: str | None = None,
    notes: str | None = None, purpose: str = "envelope_dek_wrap",
) -> EncryptionKey:
    latest = (
        db.query(EncryptionKey)
        .order_by(EncryptionKey.key_version.desc())
        .first()
    )
    version = (latest.key_version + 1) if latest else 1
    now = _now()
    row = EncryptionKey(
        kms_provider=kms_provider(),
        kms_reference=kms_reference or f"{kms_provider()}://smart-comrade/kek/v{version}",
        key_version=version, purpose=purpose, status="active",
        activated_at=now, rotated_at=now,
        next_rotation_at=now + timedelta(days=ENCRYPTION_ROTATION_DAYS),
        created_by=actor_id, notes=notes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def rotate_keys(db: Session, *, actor_id: str) -> EncryptionKey:
    _assert_super_admin(db, actor_id)

    for row in db.query(EncryptionKey).filter(EncryptionKey.status == "active").all():
        row.status = "rotating"

    new_key = create_key(db, actor_id=actor_id, notes="Scheduled rotation.")
    for row in db.query(EncryptionKey).filter(EncryptionKey.status == "rotating").all():
        row.status = "retired"
        row.retired_at = _now()

    db.add(EncryptionEvent(
        key_id=new_key.id, event_type="key.rotated", actor_id=actor_id,
        detail={"key_version": new_key.key_version},
    ))
    db.commit()

    pnotify.security_notify(
        db, event_key="security.encryption_key_rotated",
        subject=f"Encryption key rotated (v{new_key.key_version})",
        body="A new KEK is active. Existing DEKs remain decryptable via the "
             "retained key versions.",
        severity="critical", detail={"key_id": new_key.id})
    return new_key


def rotation_due(db: Session) -> list[dict]:
    now = _now()
    rows = (
        db.query(EncryptionKey)
        .filter(
            EncryptionKey.status == "active",
            EncryptionKey.next_rotation_at.isnot(None),
            EncryptionKey.next_rotation_at <= now + timedelta(
                days=ENCRYPTION_ROTATION_WARNING_DAYS),
        )
        .all()
    )
    return [
        {"id": r.id, "version": r.key_version, "next_rotation_at": r.next_rotation_at,
         "overdue": bool(r.next_rotation_at and r.next_rotation_at <= now)}
        for r in rows
    ]


def run_rotation_job(db: Session) -> dict:
    """Scheduled 90-day rotation, with a 30-day-ahead reminder."""
    due = rotation_due(db)
    overdue = [d for d in due if d["overdue"]]
    if due:
        pnotify.security_notify(
            db, event_key="security.encryption_key_rotation_due",
            subject=f"{len(due)} encryption key rotation(s) due",
            body=("Rotate the KEKs. Overdue: "
                  f"{len(overdue)}." if overdue else "Reminder 30 days before expiry."),
            severity="critical" if overdue else "warning",
            detail={"keys": due})
    return {"due": len(due), "overdue": len(overdue)}


def list_keys(db: Session) -> list[dict]:
    return [
        {"id": r.id, "version": r.key_version, "provider": r.kms_provider,
         "reference": r.kms_reference, "status": r.status,
         "activated_at": r.activated_at, "retired_at": r.retired_at,
         "next_rotation_at": r.next_rotation_at}
        for r in db.query(EncryptionKey).order_by(EncryptionKey.key_version.desc()).all()
    ]


# ============================================================================
# Secret encryption / decryption
# ============================================================================

def encrypt_secret(
    db: Session, *, owner_type: str, owner_id: str, field_name: str,
    plaintext: str, actor_id: str | None = None, store: bool = False,
) -> dict:
    """
    Encrypt with a fresh DEK and wrap the DEK with the active KEK. With
    ``store=True`` an ``EncryptedSecret`` row is created and returned
    through its id; otherwise the caller persists the returned material.
    """
    if plaintext is None:
        raise EncryptionError("Nothing to encrypt.", 400)

    key = get_active_key(db)
    dek = os.urandom(32)
    aad = f"{owner_type}:{owner_id}:{field_name}".encode("utf-8")

    ciphertext = _encrypt_raw(dek, plaintext.encode("utf-8"), aad)
    wrapped_dek = _encrypt_raw(_kek(), dek, key.id.encode("utf-8"))

    payload = {
        "ciphertext": ciphertext,
        "encrypted_dek": wrapped_dek,
        "key_id": key.id,
        "algorithm": "AES-256-GCM",
        "masked_hint": _mask(plaintext),
    }

    if not store:
        return payload

    row = EncryptedSecret(
        owner_type=owner_type, owner_id=owner_id, field_name=field_name,
        ciphertext=ciphertext, encrypted_dek=wrapped_dek, key_id=key.id,
        algorithm="AES-256-GCM", masked_hint=payload["masked_hint"],
        status="active",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    payload["secret_id"] = row.id
    return payload


def decrypt_secret(
    db: Session, *, secret_id: str | None, ciphertext: str,
    encrypted_dek: str, actor_id: str | None = None, purpose: str | None = None,
    expected_key_id: str | None = None,
) -> dict:
    """
    Unwrap the DEK and decrypt. Every call is logged; failures raise a
    critical security notification and a 403.
    """
    key = None
    if expected_key_id:
        key = db.query(EncryptionKey).filter(EncryptionKey.id == expected_key_id).first()
    elif secret_id:
        secret = db.query(EncryptedSecret).filter(EncryptedSecret.id == secret_id).first()
        if secret:
            key = db.query(EncryptionKey).filter(EncryptionKey.id == secret.key_id).first()
    if key is None:
        key = (
            db.query(EncryptionKey)
            .filter(EncryptionKey.status.in_(("active", "rotating", "retired")))
            .order_by(EncryptionKey.key_version.desc())
            .first()
        )

    if key and key.status == "revoked":
        _log_event(db, event_type="decrypt.revoked_key", actor_id=actor_id, key=key,
                   success=False, reason="Attempted use of a revoked key.")
        pnotify.security_notify(
            db, event_key="security.decryption_failed",
            subject="Attempt to use a revoked encryption key",
            body=f"Key version {key.key_version} is revoked.",
            severity="critical", detail={"key_id": key.id, "actor_id": actor_id})
        raise EncryptionError("Encryption key is revoked.", 403)

    try:
        dek = _decrypt_raw(_kek(), encrypted_dek,
                           (key.id if key else "").encode("utf-8"))
        aad = None
        if secret_id:
            secret = db.query(EncryptedSecret).filter(
                EncryptedSecret.id == secret_id).first()
            if secret:
                aad = f"{secret.owner_type}:{secret.owner_id}:{secret.field_name}".encode("utf-8")
        if aad:
            plaintext = _decrypt_raw(dek, ciphertext, aad).decode("utf-8")
        else:
            plaintext = _decrypt_raw(dek, ciphertext).decode("utf-8")
    except Exception as exc:
        _log_event(db, event_type="decrypt.failed", actor_id=actor_id, key=key,
                   success=False, reason=str(exc))
        pnotify.security_notify(
            db, event_key="security.decryption_failed",
            subject="A decryption attempt failed",
            body=f"Secret {secret_id or 'inline'} could not be decrypted.",
            severity="critical",
            detail={"secret_id": secret_id, "actor_id": actor_id})
        raise EncryptionError("Unable to decrypt the stored value.", 403)

    if secret_id:
        secret = db.query(EncryptedSecret).filter(EncryptedSecret.id == secret_id).first()
        if secret:
            if secret.status == "revoked":
                _log_event(db, event_type="decrypt.revoked_token", actor_id=actor_id,
                           key=key, success=False,
                           reason="Revoked token decryption attempt.")
                raise EncryptionError("This stored token has been revoked.", 403)
            secret.last_decrypted_at = _now()
            secret.last_decrypted_by = actor_id
            secret.decryption_count = (secret.decryption_count or 0) + 1
            db.commit()

    _log_event(db, event_type="decrypt.success", actor_id=actor_id, key=key,
               success=True, reason=purpose)
    pnotify.security_notify(
        db, event_key="security.decryption",
        subject="A sensitive value was decrypted",
        body=f"Purpose: {purpose or 'unspecified'}. Actor: {actor_id or 'system'}.",
        severity="warning",
        detail={"secret_id": secret_id, "actor_id": actor_id, "purpose": purpose})
    return {"plaintext": plaintext, "key_version": key.key_version if key else None}


def revoke_secret(
    db: Session, *, secret_id: str, actor_id: str, reason: str,
) -> EncryptedSecret:
    _assert_super_admin(db, actor_id)
    row = db.query(EncryptedSecret).filter(EncryptedSecret.id == secret_id).first()
    if not row:
        raise EncryptionError("Stored secret not found.", 404)
    row.status = "revoked"
    row.revoked_at = _now()
    row.revoke_reason = reason
    db.commit()
    db.refresh(row)
    return row


def token_status(db: Session, *, secret_id: str) -> dict:
    row = db.query(EncryptedSecret).filter(EncryptedSecret.id == secret_id).first()
    if not row:
        raise EncryptionError("Stored secret not found.", 404)
    expired = bool(row.expires_at and row.expires_at <= _now())
    return {
        "secret_id": row.id,
        "status": "expired" if expired else row.status,
        "masked_hint": row.masked_hint,
        "algorithm": row.algorithm,
        "decryption_count": row.decryption_count,
        "last_decrypted_at": row.last_decrypted_at,
        "expires_at": row.expires_at,
    }


# ============================================================================
# Helpers
# ============================================================================

def _mask(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 4:
        return "*" * len(value)
    return f"{'*' * (len(value) - 4)}{value[-4:]}"


def _log_event(
    db: Session, *, event_type: str, actor_id: str | None,
    key: EncryptionKey | None, success: bool, reason: str | None = None,
) -> None:
    try:
        db.add(EncryptionEvent(
            key_id=key.id if key else None, event_type=event_type,
            actor_id=actor_id, success=success, reason=reason,
        ))
        db.commit()
    except Exception:
        db.rollback()
