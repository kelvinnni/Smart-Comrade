"""
Attendance service — driven by meeting provider webhooks.

Never watches video. Receives join/leave timestamps from the provider,
aggregates into EventAttendance rows, and classifies participants.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventAttendance,
    EventAttendanceHeartbeat,
)
from app.services.event_service import EventError


logger = logging.getLogger(__name__)

FULL_THRESHOLD = 0.80
PARTIAL_THRESHOLD = 0.50


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _classify(total_seconds: int, event_seconds: int | None) -> str:
    if not event_seconds or event_seconds <= 0:
        return "minimal" if total_seconds > 0 else "not_attended"
    ratio = total_seconds / event_seconds
    if ratio >= FULL_THRESHOLD:
        return "full"
    if ratio >= PARTIAL_THRESHOLD:
        return "partial"
    return "minimal"


def _event_duration_seconds(event: Event) -> int | None:
    if event.ends_at and event.starts_at:
        delta = event.ends_at - event.starts_at
        return max(int(delta.total_seconds()), 0)
    return None


def _get_or_create_attendance(
    db: Session, *, event_id: str, user_id: str,
) -> EventAttendance:
    row = (
        db.query(EventAttendance)
        .filter(
            EventAttendance.event_id == event_id,
            EventAttendance.user_id == user_id,
        )
        .first()
    )
    if row:
        return row
    row = EventAttendance(
        event_id=event_id,
        user_id=user_id,
        total_duration_seconds=0,
        session_count=0,
        classification="not_attended",
    )
    db.add(row)
    db.flush()
    return row


def record_join(
    db: Session, *,
    event_id: str,
    user_id: str,
    joined_at: datetime | None = None,
    provider_participant_ref: str | None = None,
) -> EventAttendance:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventError("Event not found.", 404)

    attendance = _get_or_create_attendance(
        db, event_id=event_id, user_id=user_id,
    )

    ts = joined_at or _now()
    heartbeat = EventAttendanceHeartbeat(
        attendance_id=attendance.id,
        event_id=event_id,
        joined_at=ts,
        provider_participant_ref=provider_participant_ref,
    )
    db.add(heartbeat)

    if not attendance.first_joined_at:
        attendance.first_joined_at = ts

    db.commit()
    db.refresh(attendance)
    return attendance


def record_leave(
    db: Session, *,
    event_id: str,
    user_id: str,
    left_at: datetime | None = None,
) -> EventAttendance:
    attendance = (
        db.query(EventAttendance)
        .filter(
            EventAttendance.event_id == event_id,
            EventAttendance.user_id == user_id,
        )
        .first()
    )
    if not attendance:
        attendance = _get_or_create_attendance(
            db, event_id=event_id, user_id=user_id,
        )

    open_hb = (
        db.query(EventAttendanceHeartbeat)
        .filter(
            EventAttendanceHeartbeat.attendance_id == attendance.id,
            EventAttendanceHeartbeat.left_at.is_(None),
        )
        .order_by(EventAttendanceHeartbeat.joined_at.desc())
        .first()
    )
    if not open_hb:
        db.commit()
        db.refresh(attendance)
        return attendance

    ts = left_at or _now()
    open_hb.left_at = ts
    delta = ts - open_hb.joined_at
    open_hb.duration_seconds = max(int(delta.total_seconds()), 0)

    attendance.total_duration_seconds += open_hb.duration_seconds
    attendance.session_count += 1
    attendance.last_left_at = ts

    event = db.query(Event).filter(Event.id == event_id).first()
    attendance.classification = _classify(
        attendance.total_duration_seconds,
        _event_duration_seconds(event) if event else None,
    )

    db.commit()
    db.refresh(attendance)

    if event:
        try:
            from app.services import event_notification_service as notif_svc
            notif_svc.notify_attendance_confirmed(
                db, event=event, user_id=user_id,
                classification=attendance.classification,
            )
        except Exception:
            logger.exception(
                "[event.attendance] confirmation notification failed for %s",
                user_id,
            )
    return attendance


def list_attendance(
    db: Session, *, event_id: str,
    limit: int = 100, offset: int = 0,
) -> list[EventAttendance]:
    return (
        db.query(EventAttendance)
        .filter(EventAttendance.event_id == event_id)
        .order_by(EventAttendance.total_duration_seconds.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def get_my_attendance(
    db: Session, *, event_id: str, user_id: str,
) -> EventAttendance | None:
    return (
        db.query(EventAttendance)
        .filter(
            EventAttendance.event_id == event_id,
            EventAttendance.user_id == user_id,
        )
        .first()
    )


def count_attendees(db: Session, *, event_id: str) -> int:
    return (
        db.query(EventAttendance.user_id)
        .filter(EventAttendance.event_id == event_id)
        .distinct()
        .count()
    )