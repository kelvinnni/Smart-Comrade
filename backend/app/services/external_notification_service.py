"""
Module 013 — notification emitter.

External users have their own notification stream; internal recipients
go through Communication (007) as usual.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

EXTERNAL_EVENT_KEYS = (
    "external.registered", "external.email_verified",
    "external.verification_submitted", "external.verification_approved",
    "external.verification_rejected", "external.verification_more_info",
    "external.reverification_required", "external.profile_updated",
    "engagement.request_sent", "engagement.request_delivered",
    "engagement.request_accepted", "engagement.request_declined",
    "engagement.request_expired", "engagement.request_withdrawn",
    "relationship.created", "relationship.terminated", "relationship.suspended",
    "opportunity.submitted", "opportunity.published", "opportunity.expired",
    "opportunity.rejected", "opportunity.closed",
    "sponsorship.accepted", "sponsorship.seating_convened",
    "sponsorship.agreement_forwarded", "sponsorship.witnessed",
    "moderation.action", "moderation.appeal_decided", "external.abuse_signal",
    "external.relay.rejected",
)

MANDATORY_EVENT_KEYS = (
    "external.verification_approved", "external.verification_rejected",
    "moderation.action", "relationship.terminated", "external.abuse_signal",
    "external.reverification_required",
)


def emit(
    db: Session,
    *,
    event_key: str,
    subject: str,
    external_user_id: str | None = None,
    user_ids: list[str] | None = None,
    body: str | None = None,
    force: bool | None = None,
    force_send: bool | None = None,
    source_type: str | None = None,
    source_id: str | None = None,
    link_url: str | None = None,
) -> None:
    from app.services.notification_service import notify_user
    from app.models.pwa_external import ExternalUser

    if force_send is None:
        force_send = force if force is not None else any(
            event_key.startswith(k) for k in MANDATORY_EVENT_KEYS)

    recipients: list[str] = list(user_ids or [])
    if external_user_id:
        ext = db.query(ExternalUser).filter(ExternalUser.id == external_user_id).first()
        if ext and ext.user_id:
            recipients.append(ext.user_id)

    for user_id in {r for r in recipients if r}:
        try:
            notify_user(
                db, user_id=user_id, subject=subject,
                html_body=body, text_body=body, event_key=event_key,
                force_send=force_send, source_type=source_type or "external",
                source_id=source_id, link_url=link_url,
            )
        except Exception:  # pragma: no cover
            pass


def notify_users(
    db: Session, *, user_ids: list[str], event_key: str, subject: str,
    body: str | None = None, force: bool = False,
    source_type: str | None = None, source_id: str | None = None,
) -> None:
    emit(db, event_key=event_key, subject=subject, user_ids=user_ids, body=body,
         force=force, source_type=source_type, source_id=source_id)
