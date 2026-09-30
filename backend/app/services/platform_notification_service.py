"""
Module 014 — critical notification helper.

Every security-relevant event must produce a notification, not just an
audit row. Security notifications go to the Super Administrator and, for
the highest severities, to a wider administrative distribution list. They
are always force-sent so user preferences cannot suppress them.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

PLATFORM_EVENT_KEYS = (
    "security.fee_schedule_changed", "security.environment_config_changed",
    "security.environment_secret_rotated", "security.config_review_due",
    "security.amount_mismatch", "security.duplicate_payment",
    "security.idempotency_conflict", "security.idempotency_abuse",
    "security.webhook_signature_failed", "security.webhook_replay",
    "security.sandbox_credential_in_production",
    "security.unauthorised_config_attempt",
    "security.encryption_key_rotated", "security.decryption",
    "security.decryption_failed", "security.encryption_key_rotation_due",
    "security.rollout_changed", "security.kill_switch_activated",
    "security.kill_switch_released", "security.incident_opened",
    "security.incident_resolved", "security.financial_config_change",
    "admin.user_suspended", "admin.user_reactivated", "admin.role_changed",
    "admin.report_generated", "admin.export_generated",
    "admin.moderation_action", "admin.maintenance",
)

DISTRIBUTION_ON = {"critical", "high"}
SECURITY_DISTRIBUTION_ROLES = ("super_admin", "platform_admin", "compliance_officer")


def security_notify(
    db: Session,
    *,
    event_key: str,
    subject: str,
    body: str | None = None,
    severity: str = "warning",
    detail: dict | None = None,
    sms: bool = False,
    link_url: str | None = None,
) -> int:
    """
    Fan a security notification out to the Super Administrator and, for
    critical/high severity, to the administrative distribution list.
    Returns the number of recipients notified.
    """
    from app.services.notification_service import notify_user, users_with_roles

    roles: tuple[str, ...] = ("super_admin",)
    if severity in DISTRIBUTION_ON:
        roles = SECURITY_DISTRIBUTION_ROLES

    recipients = set(users_with_roles(db, roles))
    sent = 0
    for user_id in recipients:
        try:
            notify_user(
                db,
                user_id=user_id,
                subject=f"[{severity.upper()}] {subject}",
                html_body=body,
                text_body=body,
                sms_body=(body if sms else None),
                event_key=event_key,
                force_send=True,
                source_type="platform_admin",
                source_id=(detail or {}).get("id"),
                link_url=link_url,
                payload=detail,
            )
            sent += 1
        except Exception:  # pragma: no cover
            continue
    return sent


def user_notify(
    db: Session, *, user_id: str, event_key: str, subject: str,
    body: str | None = None, force: bool = False,
) -> None:
    from app.services.notification_service import notify_user

    try:
        notify_user(
            db, user_id=user_id, subject=subject, html_body=body, text_body=body,
            event_key=event_key, force_send=force, source_type="platform_admin",
        )
    except Exception:  # pragma: no cover
        pass
