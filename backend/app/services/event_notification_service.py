"""
Event notification service — the Events module's notification lifecycle.

Every lifecycle notification the module produces routes through
`dispatch`, which:

  1. sends through the Communication module (`notify_user`), respecting
     the recipient's `event.*` preference flag, and
  2. appends an `EventNotificationLog` row so the fan-out is auditable.

The append-only log is the module's memory of who was told what. It is
never updated and never deleted.

Kinds (VALID_NOTIFICATION_KINDS):
  event_published, event_approved, event_rejected, event_changed,
  event_cancelled, capacity_reached, attendance_confirmed,
  attendance_summary, recording_available, recording_expiring,
  recording_removed, question_answered, poll_opened, poll_results,
  reminder, class_scheduled, class_rescheduled, class_cancelled,
  class_emergency_reschedule
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import Event, EventAttendance
from app.models.event_governance import (
    EventNotificationLog,
    VALID_NOTIFICATION_KINDS,
)
from app.services.notification_service import notify_user


logger = logging.getLogger(__name__)


class EventNotificationError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Audience resolution
# ============================================================================

def publisher_and_attendee_ids(db: Session, event: Event) -> list[str]:
    """Everyone the module already knows is party to the event."""
    ids: list[str] = []
    if event.publisher_id:
        ids.append(event.publisher_id)
    rows = (
        db.query(EventAttendance.user_id)
        .filter(EventAttendance.event_id == event.id)
        .distinct()
        .all()
    )
    ids.extend(r[0] for r in rows if r[0] not in ids)
    return ids


def scope_audience_ids(db: Session, event: Event) -> list[str]:
    """
    Resolve the event's scope to a set of user ids.

    scope_type:
      group        -> members of the group
      school       -> students of the school's courses
      institution  -> students + staff affiliated to the institution
      county       -> students of institutions in the county
      regional     -> students of institutions in the region
      national     -> every user

    This is a fan-out helper, not an eligibility engine. Per-event
    eligibility rules are applied by `event_eligibility_service`.
    """
    from app.models.academic import (
        County, Course, Institution, Region, School,
        StudentEnrollment, Unit,
    )
    from app.models.user import User

    scope_type = event.scope_type
    ref = event.scope_ref_id

    if scope_type == "group":
        from app.models.group import GroupMembership
        rows = (
            db.query(GroupMembership.user_id)
            .filter(
                GroupMembership.group_id == ref,
                GroupMembership.status == "active",
            )
            .distinct()
            .all()
        )
        return [r[0] for r in rows]

    if scope_type == "national":
        return [r[0] for r in db.query(User.id).all()]

    institution_ids: list[str] = []
    if scope_type == "institution":
        institution_ids = [ref]
    elif scope_type == "school":
        school = db.query(School).filter(School.id == ref).first()
        if school:
            institution_ids = [school.institution_id]
    elif scope_type == "county":
        rows = (
            db.query(Institution.id)
            .filter(Institution.county_id == ref)
            .all()
        )
        institution_ids = [r[0] for r in rows]
    elif scope_type == "regional":
        # Region is reached through the county: Institution -> County ->
        # Region. Institution has no region_id of its own.
        rows = (
            db.query(Institution.id)
            .join(County, Institution.county_id == County.id)
            .filter(County.region_id == ref)
            .all()
        )
        institution_ids = [r[0] for r in rows]

    if not institution_ids:
        return []

    ids: list[str] = [
        r[0] for r in (
            db.query(User.id)
            .filter(User.institution_id.in_(institution_ids))
            .all()
        )
    ]
    # Students enrolled at those institutions (covers users whose
    # institution_id is not set but who have an enrolment record).
    rows = (
        db.query(StudentEnrollment.user_id)
        .filter(
            StudentEnrollment.institution_id.in_(institution_ids),
            StudentEnrollment.status == "active",
        )
        .distinct()
        .all()
    )
    for r in rows:
        if r[0] not in ids:
            ids.append(r[0])
    return ids


def resolve_audience(
    db: Session, event: Event, audience: str = "scope",
) -> list[str]:
    if audience == "publisher":
        return [event.publisher_id]
    if audience == "attendees":
        return publisher_and_attendee_ids(db, event)
    if audience in ("scope", "all"):
        merged = publisher_and_attendee_ids(db, event)
        for uid in scope_audience_ids(db, event):
            if uid not in merged:
                merged.append(uid)
        return merged
    raise EventNotificationError(f"Unknown audience '{audience}'.", 400)


# ============================================================================
# Core dispatch
# ============================================================================

def dispatch(
    db: Session,
    *,
    user_id: str,
    subject: str,
    kind: str,
    body: str | None = None,
    event_key: str | None = None,
    event_id: str | None = None,
    source_type: str | None = None,
    source_id: str | None = None,
    link_url: str | None = None,
    payload: dict | None = None,
    html_body: str | None = None,
    sms_body: str | None = None,
    force_send: bool = False,
    commit: bool = True,
) -> bool:
    """
    Send one lifecycle notification to one user and log it.

    Never raises for a delivery failure: a notification failure must not
    roll back the business operation that triggered it.
    """
    if kind not in VALID_NOTIFICATION_KINDS:
        raise EventNotificationError(
            f"Unknown notification kind '{kind}'.", 400,
        )

    event_key = event_key or f"event.{kind}"

    delivered = False
    try:
        notify_user(
            db,
            user_id=user_id,
            subject=subject,
            html_body=html_body or (f"<p>{body}</p>" if body else None),
            text_body=body or html_body,
            sms_body=sms_body,
            event_key=event_key,
            force_send=force_send,
            source_type=source_type or "event",
            source_id=source_id or event_id,
            link_url=link_url,
            payload=payload,
        )
        delivered = True
    except Exception:
        logger.exception(
            "[event.notify] delivery failed user=%s kind=%s", user_id, kind,
        )

    try:
        db.add(EventNotificationLog(
            event_id=event_id,
            user_id=user_id,
            notification_kind=kind,
            channel="email+sms+in_app" if delivered else "failed",
            payload=payload,
        ))
        if commit:
            db.commit()
    except Exception:
        logger.exception("[event.notify] log append failed user=%s", user_id)

    return delivered


def fan_out(
    db: Session,
    *,
    event: Event,
    subject: str,
    kind: str,
    body: str | None = None,
    audience: str = "scope",
    exclude: set[str] | None = None,
    link_url: str | None = None,
    payload: dict | None = None,
    force_send: bool = False,
) -> int:
    """Send one lifecycle notification to a computed audience."""
    exclude = exclude or set()
    recipients = [u for u in resolve_audience(db, event, audience)
                  if u not in exclude]
    sent = 0
    for uid in recipients:
        if dispatch(
            db,
            user_id=uid,
            subject=subject,
            body=body,
            kind=kind,
            event_id=event.id,
            source_type="event",
            source_id=event.id,
            link_url=link_url or f"/events/{event.id}",
            payload=payload,
            force_send=force_send,
            commit=False,
        ):
            sent += 1
    if recipients:
        db.commit()
    return sent


# ============================================================================
# Lifecycle helpers
# ============================================================================

def notify_event_published(db: Session, event: Event) -> int:
    return fan_out(
        db, event=event,
        subject=f"New event: {event.title}",
        body=(
            f"{event.title} is now published and starts "
            f"{event.starts_at:%Y-%m-%d %H:%M}."
        ),
        kind="event_published",
        audience="scope",
    )


def notify_event_approved(db: Session, event: Event) -> int:
    return dispatch(
        db,
        user_id=event.publisher_id,
        subject=f"Event approved: {event.title}",
        body=f"Your event '{event.title}' has been approved and published.",
        kind="event_approved",
        event_id=event.id,
        link_url=f"/events/{event.id}",
    )


def notify_event_rejected(
    db: Session, event: Event, reason: str,
) -> bool:
    return dispatch(
        db,
        user_id=event.publisher_id,
        subject=f"Event rejected: {event.title}",
        body=f"Your event '{event.title}' was rejected. Reason: {reason}",
        kind="event_rejected",
        event_id=event.id,
        link_url=f"/events/{event.id}",
        payload={"reason": reason},
    )


def notify_event_changed(
    db: Session, event: Event, change_summary: str,
) -> int:
    return fan_out(
        db, event=event,
        subject=f"Event updated: {event.title}",
        body=f"'{event.title}' has changed. {change_summary}",
        kind="event_changed",
        audience="attendees",
    )


def notify_event_cancelled(db: Session, event: Event, reason: str) -> int:
    return fan_out(
        db, event=event,
        subject=f"Event cancelled: {event.title}",
        body=f"'{event.title}' has been cancelled. Reason: {reason}",
        kind="event_cancelled",
        audience="attendees",
        payload={"reason": reason},
    )


def notify_capacity_reached(db: Session, event: Event) -> bool:
    return dispatch(
        db,
        user_id=event.publisher_id,
        subject=f"Event at capacity: {event.title}",
        body=(
            f"'{event.title}' has reached its declared capacity of "
            f"{event.max_participants} participants."
        ),
        kind="capacity_reached",
        event_id=event.id,
    )


def notify_attendance_confirmed(
    db: Session, *, event: Event, user_id: str, classification: str,
) -> bool:
    return dispatch(
        db,
        user_id=user_id,
        subject=f"Attendance recorded: {event.title}",
        body=(
            f"Your attendance for '{event.title}' was recorded as "
            f"{classification}."
        ),
        kind="attendance_confirmed",
        event_id=event.id,
        link_url=f"/events/{event.id}/attendance/me",
    )


def notify_attendance_summary(
    db: Session, *, event: Event, user_ids: list[str], summary: str,
) -> int:
    sent = 0
    for uid in user_ids:
        if dispatch(
            db,
            user_id=uid,
            subject=f"Attendance summary: {event.title}",
            body=summary,
            kind="attendance_summary",
            event_id=event.id,
            commit=False,
        ):
            sent += 1
    if user_ids:
        db.commit()
    return sent


def notify_recording_available(
    db: Session, *, event: Event, recording_id: str, url: str,
) -> int:
    return fan_out(
        db, event=event,
        subject=f"Recording available: {event.title}",
        body=(
            f"A recording of '{event.title}' is now available to "
            f"participants."
        ),
        kind="recording_available",
        audience="attendees",
        link_url=f"/events/{event.id}/recordings",
        payload={"recording_id": recording_id, "url": url},
    )


def notify_recording_expiring(
    db: Session, *, event: Event, recording_id: str, expires_at,
) -> int:
    return fan_out(
        db, event=event,
        subject=f"Recording expiring: {event.title}",
        body=(
            f"The recording of '{event.title}' will be removed from the "
            f"provider on {expires_at:%Y-%m-%d}."
        ),
        kind="recording_expiring",
        audience="attendees",
        link_url=f"/events/{event.id}/recordings",
        payload={"recording_id": recording_id},
    )


def notify_recording_removed(
    db: Session, *, event: Event, recording_id: str,
) -> int:
    return fan_out(
        db, event=event,
        subject=f"Recording removed: {event.title}",
        body=f"The recording of '{event.title}' has been removed.",
        kind="recording_removed",
        audience="attendees",
        payload={"recording_id": recording_id},
    )


def notify_question_answered(
    db: Session, *, event: Event, question_id: str, asker_id: str,
    answer_body: str,
) -> bool:
    return dispatch(
        db,
        user_id=asker_id,
        subject=f"Your question was answered: {event.title}",
        body=answer_body,
        kind="question_answered",
        event_id=event.id,
        link_url=f"/events/{event.id}/questions",
        payload={"question_id": question_id},
    )


def notify_poll_opened(
    db: Session, *, event: Event, poll_id: str, question: str,
) -> int:
    return fan_out(
        db, event=event,
        subject=f"New poll: {event.title}",
        body=question,
        kind="poll_opened",
        audience="attendees",
        link_url=f"/events/{event.id}/polls",
        payload={"poll_id": poll_id},
    )


def notify_poll_results(
    db: Session, *, event: Event, poll_id: str, question: str,
) -> int:
    return fan_out(
        db, event=event,
        subject=f"Poll results: {event.title}",
        body=question,
        kind="poll_results",
        audience="attendees",
        link_url=f"/polls/{poll_id}/results",
        payload={"poll_id": poll_id},
    )


def notify_reminder(
    db: Session, *, user_id: str, event_id: str | None,
    subject: str, body: str, link_url: str | None = None,
) -> bool:
    return dispatch(
        db,
        user_id=user_id,
        subject=subject,
        body=body,
        kind="reminder",
        event_id=event_id,
        link_url=link_url,
    )
