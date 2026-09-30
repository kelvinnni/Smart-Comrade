"""
Module 010 — notification emitter.

Productivity produces events; Communication (007) delivers them. The
``productivity.`` prefix is registered so preferences can mute this
category independently of the rest of the platform.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

PRODUCTIVITY_EVENT_KEYS = (
    "productivity.task.due",
    "productivity.task.overdue",
    "productivity.session.reminder",
    "productivity.goal.milestone_reached",
    "productivity.goal.overdue",
    "productivity.catchup.suggested",
    "productivity.catchup.task_created",
    "productivity.catchup.overdue",
    "productivity.reminder",
    "productivity.ai.pass_purchased",
    "productivity.ai.allowance_low",
    "productivity.ai.allowance_exhausted",
)


def emit(
    db: Session,
    *,
    user_id: str,
    event_key: str,
    subject: str,
    body: str | None = None,
    sms_body: str | None = None,
    link_url: str | None = None,
    source_type: str | None = None,
    source_id: str | None = None,
    force_send: bool = False,
) -> None:
    from app.services.notification_service import notify_user

    try:
        notify_user(
            db,
            user_id=user_id,
            subject=subject,
            html_body=body,
            text_body=body,
            sms_body=sms_body,
            event_key=event_key,
            force_send=force_send,
            source_type=source_type or "productivity",
            source_id=source_id,
            link_url=link_url,
        )
    except Exception:  # pragma: no cover — delivery must never break the action
        pass
