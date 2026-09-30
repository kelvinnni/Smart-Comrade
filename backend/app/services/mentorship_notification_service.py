"""
Module 008 — notification emitter.

Delivered through Communication (007). Certification and security
notifications are mandatory and cannot be muted by preferences.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

MENTORSHIP_EVENT_KEYS = (
    "mentorship.requested", "mentorship.accepted", "mentorship.declined",
    "mentorship.terminated", "mentorship.suspended", "mentorship.private_requested",
    "session.proposed", "session.confirmed", "session.cancelled",
    "session.reminder", "session.missed", "session.completed",
    "goal.created", "goal.milestone_reached", "goal.completed", "goal.overdue",
    "certification.granted", "certification.renewed", "certification.suspended",
    "certification.revoked", "certification.expiring",
    "group_mentorship.requested", "group_mentorship.accepted",
    "group_mentorship.declined", "group_mentorship.concluded",
    "group_mentorship.no_show", "evaluation.completed", "evaluation.appealed",
    "feedback.requested", "mentorship.feedback_received",
    "mentorship.ai.allowance_low", "mentorship.ai.pass_purchased",
)

MANDATORY_EVENT_KEYS = (
    "certification.granted", "certification.renewed", "certification.suspended",
    "certification.revoked", "mentorship.misconduct.opened",
)


def emit(
    db: Session,
    *,
    user_id: str | None = None,
    external_user_id: str | None = None,
    event_key: str,
    subject: str,
    body: str | None = None,
    sms_body: str | None = None,
    link_url: str | None = None,
    source_type: str | None = None,
    source_id: str | None = None,
    force_send: bool = False,
) -> None:
    """
    Send one mentorship notification. External mentors have no ``users``
    row in the mentorship context, so those events are recorded as in-app
    notifications for the PWA notification stream instead.

    ``force_send`` bypasses user preferences; mandatory event keys are
    force-sent regardless.
    """
    from app.services.notification_service import notify_user

    force = force_send or any(event_key.startswith(k) for k in MANDATORY_EVENT_KEYS)

    if user_id:
        try:
            notify_user(
                db,
                user_id=user_id,
                subject=subject,
                html_body=body,
                text_body=body,
                sms_body=sms_body,
                event_key=event_key,
                force_send=force,
                source_type=source_type or "mentorship",
                source_id=source_id,
                link_url=link_url,
            )
        except Exception:  # pragma: no cover
            pass
        return

    if external_user_id:
        try:
            from app.models.pwa_external import ExternalUser

            ext = (
                db.query(ExternalUser)
                .filter(ExternalUser.id == external_user_id)
                .first()
            )
            if ext and ext.user_id:
                notify_user(
                    db,
                    user_id=ext.user_id,
                    subject=subject,
                    html_body=body,
                    text_body=body,
                    event_key=event_key,
                    force_send=force,
                    source_type=source_type or "mentorship",
                    source_id=source_id,
                    link_url=link_url,
                )
        except Exception:  # pragma: no cover
            pass
