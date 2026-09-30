"""
Participant-directed communication.

The organiser may send a message to the event's audience without the
audience list ever being handed back. A message records how many
recipients it reached; the recipient identities stay in the join table
and are never returned to the sender.

Audiences:
  attendees  everyone the module has recorded as attending
  scope      the scope audience
  eligible   the scope audience, narrowed by the event's eligibility rules
  all        attendees ∪ scope
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.event_governance import (
    EventParticipantMessage,
    EventParticipantMessageRecipient,
    VALID_MESSAGE_AUDIENCES,
)


logger = logging.getLogger(__name__)


class EventParticipationError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _resolve_recipients(
    db: Session, *, event: Event, audience: str,
) -> list[str]:
    from app.services import event_eligibility_service as elig
    from app.services.event_notification_service import (
        publisher_and_attendee_ids,
        resolve_audience,
    )

    if audience == "attendees":
        return publisher_and_attendee_ids(db, event)
    if audience == "scope":
        return resolve_audience(db, event, audience="scope")
    if audience == "all":
        return resolve_audience(db, event, audience="all")
    if audience == "eligible":
        scope = resolve_audience(db, event, audience="scope")
        return elig.filter_eligible(db, event=event, user_ids=scope)
    raise EventParticipationError(
        f"Unknown message audience '{audience}'.", 400,
    )


def send_message(
    db: Session, *,
    event_id: str,
    sender_id: str,
    subject: str,
    body: str,
    audience: str = "attendees",
) -> EventParticipantMessage:
    """
    Fan a message out to the chosen audience and record it. The recipient
    count is stored; the recipient list is not exposed to the sender.
    """
    if audience not in VALID_MESSAGE_AUDIENCES:
        raise EventParticipationError(
            f"Unknown message audience '{audience}'.", 400,
        )
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventParticipationError("Event not found.", 404)
    if not subject or not subject.strip():
        raise EventParticipationError("A subject is required.", 400)
    if not body or not body.strip():
        raise EventParticipationError("A message body is required.", 400)

    recipients = _resolve_recipients(db, event=event, audience=audience)

    message = EventParticipantMessage(
        event_id=event_id,
        sender_id=sender_id,
        subject=subject,
        body=body,
        audience=audience,
        recipient_count=0,
    )
    db.add(message)
    db.flush()

    from app.services import event_notification_service as notif_svc

    now = _now()
    delivered = 0
    seen: set[str] = set()
    for uid in recipients:
        if uid in seen:
            continue
        seen.add(uid)
        db.add(EventParticipantMessageRecipient(
            message_id=message.id,
            user_id=uid,
            delivered_at=None,
        ))
        if notif_svc.dispatch(
            db,
            user_id=uid,
            subject=subject,
            body=body,
            kind="event_changed",
            event_id=event_id,
            source_type="event_participant_message",
            source_id=message.id,
            link_url=f"/events/{event_id}",
            payload={"message_id": message.id, "audience": audience},
            commit=False,
        ):
            delivered += 1

    message.recipient_count = len(seen)
    if seen:
        # Mark delivery timestamps for the rows we created.
        db.query(EventParticipantMessageRecipient).filter(
            EventParticipantMessageRecipient.message_id == message.id,
            EventParticipantMessageRecipient.delivered_at.is_(None),
        ).update({"delivered_at": now}, synchronize_session=False)

    db.commit()
    db.refresh(message)
    logger.info(
        "[event.message] %s -> audience=%s recipients=%d (delivered=%d)",
        message.id, audience, len(seen), delivered,
    )
    return message


def list_messages(
    db: Session, *, event_id: str, sender_id: str | None = None,
    limit: int = 100,
) -> list[EventParticipantMessage]:
    """Messages sent for an event. Never includes recipient identities."""
    q = db.query(EventParticipantMessage).filter(
        EventParticipantMessage.event_id == event_id,
    )
    if sender_id:
        q = q.filter(EventParticipantMessage.sender_id == sender_id)
    return (
        q.order_by(EventParticipantMessage.created_at.desc())
        .limit(limit)
        .all()
    )


def list_my_messages(
    db: Session, *, user_id: str, limit: int = 100,
) -> list[EventParticipantMessage]:
    """Messages this user received."""
    rows = (
        db.query(EventParticipantMessage)
        .join(
            EventParticipantMessageRecipient,
            EventParticipantMessageRecipient.message_id
            == EventParticipantMessage.id,
        )
        .filter(EventParticipantMessageRecipient.user_id == user_id)
        .order_by(EventParticipantMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    return rows
