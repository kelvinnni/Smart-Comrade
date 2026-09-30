"""
Event reminder service — 24h, 1h and 15m nudges.

A reminder is a row in `event_reminders` with a `scheduled_for` time. A
sweep (`deliver_due_reminders`) is intended to run on a schedule (Celery
beat or cron). It picks up due rows, sends one notification through the
event notification service, and marks the row sent.

Class reminders are not tied to an event row; they carry
`detail = "class:<id>"` and resolve their subject from the class.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.event_governance import EventReminder


logger = logging.getLogger(__name__)


REMINDER_OFFSETS_HOURS = (24, 1, 0.25)
_OFFSET_TO_TYPE = {24: "24h", 1: "1h", 0.25: "15m"}


class EventReminderError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ============================================================================
# Scheduling
# ============================================================================

def schedule_event_reminders(
    db: Session, *, event: Event, user_ids: list[str] | None = None,
) -> int:
    """
    Create 24h/1h/15m reminders for the event's audience (or an explicit
    list). Offsets already in the past are skipped.
    """
    from app.services.event_notification_service import resolve_audience

    if user_ids is None:
        user_ids = resolve_audience(db, event, audience="scope")

    start = _aware(event.starts_at)
    now = _now()
    created = 0
    for uid in user_ids:
        for offset_hours in REMINDER_OFFSETS_HOURS:
            scheduled_for = start - timedelta(hours=offset_hours)
            if scheduled_for <= now:
                continue
            db.add(EventReminder(
                event_id=event.id,
                user_id=uid,
                reminder_type=_OFFSET_TO_TYPE[offset_hours],
                scheduled_for=scheduled_for,
                status="scheduled",
            ))
            created += 1
    if created:
        db.commit()
    return created


def cancel_event_reminders(
    db: Session, *, event_id: str, reason: str = "cancelled",
) -> int:
    """Cancel every still-scheduled reminder for an event."""
    n = (
        db.query(EventReminder)
        .filter(
            EventReminder.event_id == event_id,
            EventReminder.status == "scheduled",
        )
        .update(
            {"status": "cancelled", "detail": reason},
            synchronize_session=False,
        )
    )
    if n:
        db.commit()
    return n


# ============================================================================
# Delivery sweep
# ============================================================================

def _event_body(event: Event, reminder_type: str) -> str:
    when = _aware(event.starts_at)
    if reminder_type == "24h":
        return (
            f"'{event.title}' starts tomorrow at {when:%H:%M} "
            f"({when:%Y-%m-%d})."
        )
    if reminder_type == "1h":
        return f"'{event.title}' starts in one hour ({when:%H:%M})."
    return f"'{event.title}' starts in 15 minutes."


def _class_body(event_class, reminder_type: str) -> str:
    when = _aware(event_class.starts_at)
    if reminder_type == "24h":
        return (
            f"{event_class.title} is scheduled for tomorrow at "
            f"{when:%H:%M}."
        )
    if reminder_type == "1h":
        return f"{event_class.title} starts in one hour ({when:%H:%M})."
    return f"{event_class.title} starts in 15 minutes."


def deliver_due_reminders(
    db: Session, *, batch_size: int = 200,
) -> dict:
    """
    Send every reminder whose scheduled_for has arrived and is still
    'scheduled'. Missing targets (deleted event/class) are marked
    'skipped' rather than retried forever.
    """
    from app.services import event_notification_service as notif_svc

    now = _now()
    rows = (
        db.query(EventReminder)
        .filter(
            EventReminder.status == "scheduled",
            EventReminder.scheduled_for <= now,
        )
        .order_by(EventReminder.scheduled_for.asc())
        .limit(batch_size)
        .all()
    )

    sent = 0
    skipped = 0
    for r in rows:
        subject: str | None = None
        body: str | None = None
        event_id: str | None = r.event_id
        link_url: str | None = None

        if r.detail and r.detail.startswith("class:"):
            class_id = r.detail.split(":", 1)[1]
            from app.models.event_class import EventClass

            event_class = (
                db.query(EventClass)
                .filter(EventClass.id == class_id)
                .first()
            )
            if not event_class or event_class.status == "cancelled":
                r.status = "skipped"
                skipped += 1
                continue
            subject = f"Reminder: {event_class.title}"
            body = _class_body(event_class, r.reminder_type)
            link_url = f"/classes/{class_id}"
        else:
            event = (
                db.query(Event)
                .filter(Event.id == r.event_id)
                .first()
                if r.event_id else None
            )
            if not event or event.status in ("cancelled", "archived"):
                r.status = "skipped"
                skipped += 1
                continue
            subject = f"Reminder: {event.title}"
            body = _event_body(event, r.reminder_type)
            link_url = f"/events/{event.id}"

        ok = notif_svc.dispatch(
            db,
            user_id=r.user_id,
            subject=subject,
            body=body,
            kind="reminder",
            event_id=event_id,
            source_type="event_reminder",
            source_id=r.id,
            link_url=link_url,
            commit=False,
        )
        r.status = "sent"
        r.sent_at = now
        if ok:
            sent += 1

    if rows:
        db.commit()
    return {"sent": sent, "skipped": skipped, "total": len(rows)}


def list_reminders(
    db: Session, *,
    event_id: str | None = None,
    user_id: str | None = None,
    status: str | None = None,
    limit: int = 200,
) -> list[EventReminder]:
    q = db.query(EventReminder)
    if event_id:
        q = q.filter(EventReminder.event_id == event_id)
    if user_id:
        q = q.filter(EventReminder.user_id == user_id)
    if status:
        q = q.filter(EventReminder.status == status)
    return (
        q.order_by(EventReminder.scheduled_for.asc()).limit(limit).all()
    )
