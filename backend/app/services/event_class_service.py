"""
Class service — the teaching face of the Events module.

A verified lecturer (verified institutional email + an on-file
affiliation to the unit's institution) creates a class bound to a unit.
No per-class approval. The service enforces the scheduling envelope,
the four-hour lead time (with an emergency override), the join window,
and conflict detection; it writes an append-only change audit and fans
out notifications and reminders to the unit's cohort.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.academic import (
    Course,
    School,
    Unit,
    UnitMembership,
)
from app.models.event_class import (
    CLASS_EARLIEST_START_HOUR,
    CLASS_LATEST_END_HOUR,
    CLASS_LEAD_TIME_HOURS,
    CLASS_MAX_DURATION_MINUTES,
    CLASS_MIN_DURATION_MINUTES,
    FREE_JOIN_MINUTES,
    JOIN_WINDOW_OPENS_MINUTES_BEFORE,
    LATE_JOIN_LIMIT_MINUTES,
    ClassAttendance,
    ClassAttendanceHeartbeat,
    ClassChangeAudit,
    ClassScheduleConflict,
    EventClass,
    UnitInstructorAssignment,
)
from app.models.lecturer_affiliation import LecturerAffiliation
from app.models.user import User


logger = logging.getLogger(__name__)

FULL_THRESHOLD = 0.80
PARTIAL_THRESHOLD = 0.50

# Reminder offsets (hours before start)
REMINDER_OFFSETS = (24, 1, 0.25)


class EventClassError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ============================================================================
# Resolution helpers
# ============================================================================

def unit_institution_id(db: Session, unit_id: str) -> str:
    unit = db.query(Unit).filter(Unit.id == unit_id).first()
    if not unit:
        raise EventClassError("Unit not found.", 404)
    course = db.query(Course).filter(Course.id == unit.course_id).first()
    if not course:
        raise EventClassError("Unit has no course.", 409)
    school = db.query(School).filter(School.id == course.school_id).first()
    if not school:
        raise EventClassError("Course has no school.", 409)
    return school.institution_id


def assert_can_teach(
    db: Session, *, lecturer_id: str, unit_id: str,
) -> tuple[str, bool]:
    """
    Enforce the two-part gate. Returns (institution_id, is_unit_instructor).
    """
    user = db.query(User).filter(User.id == lecturer_id).first()
    if not user:
        raise EventClassError("Lecturer not found.", 404)
    if user.user_type != "lecturer":
        raise EventClassError("Only lecturers may create classes.", 403)
    if not user.email_verified:
        raise EventClassError(
            "Your institutional email must be verified before you can "
            "create a class.",
            403,
        )

    institution_id = unit_institution_id(db, unit_id)

    aff = (
        db.query(LecturerAffiliation)
        .filter(
            LecturerAffiliation.user_id == lecturer_id,
            LecturerAffiliation.institution_id == institution_id,
            LecturerAffiliation.verification_status == "verified",
        )
        .first()
    )
    if not aff:
        raise EventClassError(
            "You have no verified affiliation to the institution that "
            "owns this unit.",
            403,
        )

    assignment = (
        db.query(UnitInstructorAssignment)
        .filter(
            UnitInstructorAssignment.unit_id == unit_id,
            UnitInstructorAssignment.lecturer_id == lecturer_id,
            UnitInstructorAssignment.status == "active",
        )
        .first()
    )
    return institution_id, bool(assignment)


# ============================================================================
# Scheduling envelope / lead time
# ============================================================================

def validate_schedule(
    starts_at: datetime,
    ends_at: datetime,
    *,
    now: datetime | None = None,
    emergency: bool = False,
    emergency_reason: str | None = None,
) -> int:
    """
    Validate the shape and lead time of a class. Returns the duration in
    minutes. Emergency override (below the 4-hour floor) requires a
    reason that students will see.
    """
    now = now or _now()
    starts_at = _aware(starts_at)
    ends_at = _aware(ends_at)

    if ends_at <= starts_at:
        raise EventClassError("ends_at must be after starts_at.", 400)

    minutes = int((ends_at - starts_at).total_seconds() // 60)
    if minutes < CLASS_MIN_DURATION_MINUTES:
        raise EventClassError(
            f"A class must run at least {CLASS_MIN_DURATION_MINUTES} minutes.",
            400,
        )
    if minutes > CLASS_MAX_DURATION_MINUTES:
        raise EventClassError(
            f"A class may run at most {CLASS_MAX_DURATION_MINUTES} minutes.",
            400,
        )

    if starts_at.hour < CLASS_EARLIEST_START_HOUR:
        raise EventClassError(
            f"A class cannot start before {CLASS_EARLIEST_START_HOUR}:00 AM.",
            400,
        )
    if (ends_at.hour, ends_at.minute) > (CLASS_LATEST_END_HOUR, 0):
        raise EventClassError(
            f"A class cannot run past {CLASS_LATEST_END_HOUR}:00.",
            400,
        )

    lead = starts_at - now
    if lead < timedelta(hours=CLASS_LEAD_TIME_HOURS):
        if not emergency:
            raise EventClassError(
                f"A class must be set at least {CLASS_LEAD_TIME_HOURS} hours "
                f"before it starts. Use the emergency override to schedule "
                f"below that floor.",
                400,
            )
        if not emergency_reason or not emergency_reason.strip():
            raise EventClassError(
                "An emergency override requires a reason that students "
                "will see.",
                400,
            )

    return minutes


# ============================================================================
# Join window
# ============================================================================

def join_window(event_class: EventClass) -> dict:
    start = _aware(event_class.starts_at)
    end = _aware(event_class.ends_at)
    half = start + (end - start) / 2

    opens_at = start - timedelta(minutes=JOIN_WINDOW_OPENS_MINUTES_BEFORE)
    free_until = start + timedelta(minutes=FREE_JOIN_MINUTES)
    late_until = start + timedelta(minutes=LATE_JOIN_LIMIT_MINUTES)
    closes_at = min(late_until, half)
    return {
        "opens_at": opens_at,
        "free_until": free_until,
        "late_until": late_until,
        "closes_at": closes_at,
        "scheduled_start": start,
        "scheduled_end": end,
    }


def join_disposition(
    event_class: EventClass, *, now: datetime | None = None,
) -> str:
    """
    'not_open' | 'on_time' | 'late' | 'closed'
    """
    now = now or _now()
    w = join_window(event_class)
    if now < w["opens_at"]:
        return "not_open"
    if now <= w["free_until"]:
        return "on_time"
    if now <= w["closes_at"]:
        return "late"
    return "closed"


# ============================================================================
# Conflict detection
# ============================================================================

def _is_exam(assessment) -> bool:
    vals = {
        str(getattr(assessment, "type", "") or "").lower(),
        str(getattr(assessment, "category", "") or "").lower(),
    }
    return "exam" in vals or any("exam" in v for v in vals)


def detect_conflicts(
    db: Session,
    *,
    lecturer_id: str,
    unit_id: str,
    institution_id: str,
    starts_at: datetime,
    ends_at: datetime,
    exclude_class_id: str | None = None,
) -> list[dict]:
    """
    Detect and record conflicts. Returns the list of conflict dicts.

    Rules:
      lecturer double-booking  -> hard_block
      confirmed exam period    -> hard_block
      student class clash      -> warn (notified, never blocked)
      assessment clash         -> warn
    """
    starts_at = _aware(starts_at)
    ends_at = _aware(ends_at)
    found: list[dict] = []

    open_statuses = ("scheduled", "rescheduled", "live")

    # 1. Lecturer double-booking — a lecturer cannot be in two places.
    q = (
        db.query(EventClass)
        .filter(
            EventClass.lecturer_id == lecturer_id,
            EventClass.status.in_(open_statuses),
            EventClass.starts_at < ends_at,
            EventClass.ends_at > starts_at,
        )
    )
    if exclude_class_id:
        q = q.filter(EventClass.id != exclude_class_id)
    for other in q.all():
        found.append({
            "conflict_type": "lecturer_double_booking",
            "severity": "hard_block",
            "related_id": other.id,
            "affected_user_id": lecturer_id,
            "details": (
                f"Lecturer already booked {other.starts_at}–{other.ends_at}."
            ),
        })

    # 2. Assessment / exam-period clash for the unit's cohort
    try:
        from app.models.assessment import Assessment

        assess_q = (
            db.query(Assessment)
            .filter(
                Assessment.start_at.isnot(None),
                Assessment.end_at.isnot(None),
                Assessment.start_at < ends_at,
                Assessment.end_at > starts_at,
            )
        )
        if institution_id:
            assess_q = assess_q.filter(
                Assessment.institution_id == institution_id,
            )
        for assess in assess_q.limit(50).all():
            if _is_exam(assess):
                found.append({
                    "conflict_type": "exam_period_clash",
                    "severity": "hard_block",
                    "related_id": assess.id,
                    "affected_user_id": None,
                    "details": (
                        f"Confirmed examination '{assess.title}' overlaps "
                        f"this class window."
                    ),
                })
            else:
                found.append({
                    "conflict_type": "assessment_clash",
                    "severity": "warn",
                    "related_id": assess.id,
                    "affected_user_id": None,
                    "details": (
                        f"Assessment '{assess.title}' overlaps this class."
                    ),
                })
    except Exception:  # assessment module optional at import time
        logger.debug("[event.class] assessment clash check skipped.")

    # 3. Student class clash — detect, notify, never block.
    member_ids = {
        row.user_id
        for row in (
            db.query(UnitMembership)
            .filter(
                UnitMembership.unit_id == unit_id,
                UnitMembership.status == "active",
            )
            .all()
        )
    }
    if member_ids:
        overlap_q = (
            db.query(EventClass)
            .filter(
                EventClass.status.in_(open_statuses),
                EventClass.starts_at < ends_at,
                EventClass.ends_at > starts_at,
            )
        )
        if exclude_class_id:
            overlap_q = overlap_q.filter(EventClass.id != exclude_class_id)
        for other in overlap_q.limit(50).all():
            other_members = {
                row.user_id
                for row in (
                    db.query(UnitMembership)
                    .filter(
                        UnitMembership.unit_id == other.unit_id,
                        UnitMembership.status == "active",
                    )
                    .all()
                )
            }
            shared = member_ids & other_members
            for uid in shared:
                found.append({
                    "conflict_type": "student_class_clash",
                    "severity": "warn",
                    "related_id": other.id,
                    "affected_user_id": uid,
                    "details": (
                        f"Student has another class {other.starts_at}–"
                        f"{other.ends_at}."
                    ),
                })

    return found


def _persist_conflicts(
    db: Session, *, class_id: str, conflicts: list[dict],
) -> None:
    for c in conflicts:
        db.add(ClassScheduleConflict(
            class_id=class_id,
            related_id=c.get("related_id"),
            conflict_type=c["conflict_type"],
            severity=c["severity"],
            affected_user_id=c.get("affected_user_id"),
            details=c.get("details"),
        ))


# ============================================================================
# Cohort + notifications
# ============================================================================

def unit_cohort_ids(db: Session, *, unit_id: str) -> list[str]:
    rows = (
        db.query(UnitMembership.user_id)
        .filter(
            UnitMembership.unit_id == unit_id,
            UnitMembership.status == "active",
        )
        .all()
    )
    return [r[0] for r in rows]


def _notify_cohort(
    db: Session,
    *,
    event_class: EventClass,
    subject: str,
    body: str,
    event_key: str,
    notification_kind: str,
) -> int:
    from app.services import event_notification_service as notif_svc

    cohort = unit_cohort_ids(db, unit_id=event_class.unit_id)
    sent = 0
    for uid in cohort:
        try:
            notif_svc.dispatch(
                db,
                event_id=None,
                user_id=uid,
                subject=subject,
                body=body,
                event_key=event_key,
                kind=notification_kind,
                source_type="event_class",
                source_id=event_class.id,
                link_url=f"/classes/{event_class.id}",
            )
            sent += 1
        except Exception:
            logger.exception("[event.class] notify failed for %s", uid)
    return sent


def schedule_class_reminders(
    db: Session, *, event_class: EventClass,
) -> int:
    from app.models.event_governance import EventReminder

    cohort = unit_cohort_ids(db, unit_id=event_class.unit_id)
    start = _aware(event_class.starts_at)
    created = 0
    for uid in cohort:
        for offset_hours in REMINDER_OFFSETS:
            scheduled_for = start - timedelta(hours=offset_hours)
            if scheduled_for <= _now():
                continue
            reminder_type = {
                24: "24h", 1: "1h", 0.25: "15m",
            }[offset_hours]
            db.add(EventReminder(
                event_id=None,
                user_id=uid,
                reminder_type=reminder_type,
                scheduled_for=scheduled_for,
                status="scheduled",
                detail=f"class:{event_class.id}",
            ))
            created += 1
    if created:
        db.commit()
    return created


# ============================================================================
# Create / reschedule / cancel
# ============================================================================

def create_class(
    db: Session, *, lecturer_id: str, data,
    emergency: bool = False,
) -> EventClass:
    institution_id, is_unit_instructor = assert_can_teach(
        db, lecturer_id=lecturer_id, unit_id=data.unit_id,
    )

    validate_schedule(
        data.starts_at, data.ends_at,
        emergency=emergency,
        emergency_reason=getattr(data, "emergency_reason", None),
    )

    consent_mode = (
        "unit_instructor"
        if is_unit_instructor and not getattr(data, "force_seminar", False)
        else "seminar"
    )

    event_class = EventClass(
        lecturer_id=lecturer_id,
        unit_id=data.unit_id,
        institution_id=institution_id,
        semester_id=getattr(data, "semester_id", None),
        title=data.title,
        description=getattr(data, "description", None),
        starts_at=data.starts_at,
        ends_at=data.ends_at,
        location=getattr(data, "location", None),
        virtual_link=getattr(data, "virtual_link", None),
        meeting_provider=getattr(data, "meeting_provider", None),
        meeting_id=getattr(data, "meeting_id", None),
        status="scheduled",
        consent_mode=consent_mode,
        is_emergency=emergency,
        emergency_reason=getattr(data, "emergency_reason", None),
    )
    db.add(event_class)
    db.flush()

    conflicts = detect_conflicts(
        db,
        lecturer_id=lecturer_id,
        unit_id=data.unit_id,
        institution_id=institution_id,
        starts_at=data.starts_at,
        ends_at=data.ends_at,
        exclude_class_id=event_class.id,
    )
    hard_blocks = [c for c in conflicts if c["severity"] == "hard_block"]
    if hard_blocks:
        db.rollback()
        raise EventClassError(hard_blocks[0]["details"] or "Scheduling conflict.", 409)

    _persist_conflicts(db, class_id=event_class.id, conflicts=conflicts)
    db.add(ClassChangeAudit(
        class_id=event_class.id,
        actor_id=lecturer_id,
        change_type="created",
        from_json=None,
        to_json={
            "starts_at": _aware(data.starts_at).isoformat(),
            "ends_at": _aware(data.ends_at).isoformat(),
            "consent_mode": consent_mode,
        },
        reason="Class created.",
    ))
    db.commit()
    db.refresh(event_class)

    _notify_cohort(
        db,
        event_class=event_class,
        subject=f"Class scheduled: {event_class.title}",
        body=(
            f"{event_class.title} is scheduled for "
            f"{_aware(event_class.starts_at):%Y-%m-%d %H:%M}."
            + (
                f" Emergency scheduling: {event_class.emergency_reason}"
                if event_class.is_emergency else ""
            )
        ),
        event_key="event.class_scheduled",
        notification_kind="class_scheduled",
    )
    schedule_class_reminders(db, event_class=event_class)

    logger.info("[event.class] created %s (mode=%s)", event_class.id, consent_mode)
    return event_class


def reschedule_class(
    db: Session, *, class_id: str, lecturer_id: str,
    starts_at: datetime, ends_at: datetime,
    reason: str | None = None, emergency: bool = False,
) -> EventClass:
    event_class = db.query(EventClass).filter(EventClass.id == class_id).first()
    if not event_class:
        raise EventClassError("Class not found.", 404)
    if event_class.lecturer_id != lecturer_id:
        raise EventClassError("Only the lecturer may reschedule this class.", 403)
    if event_class.status in ("completed", "cancelled"):
        raise EventClassError(
            f"Cannot reschedule a class in status '{event_class.status}'.", 409,
        )

    validate_schedule(
        starts_at, ends_at,
        emergency=emergency, emergency_reason=reason,
    )

    conflicts = detect_conflicts(
        db,
        lecturer_id=lecturer_id,
        unit_id=event_class.unit_id,
        institution_id=event_class.institution_id,
        starts_at=starts_at,
        ends_at=ends_at,
        exclude_class_id=class_id,
    )
    hard_blocks = [c for c in conflicts if c["severity"] == "hard_block"]
    if hard_blocks:
        raise EventClassError(hard_blocks[0]["details"] or "Scheduling conflict.", 409)

    before = {
        "starts_at": _aware(event_class.starts_at).isoformat(),
        "ends_at": _aware(event_class.ends_at).isoformat(),
    }
    event_class.starts_at = starts_at
    event_class.ends_at = ends_at
    event_class.status = "rescheduled"
    event_class.reschedule_count += 1
    if emergency:
        event_class.is_emergency = True
        event_class.emergency_reason = reason

    _persist_conflicts(db, class_id=class_id, conflicts=conflicts)
    db.add(ClassChangeAudit(
        class_id=class_id,
        actor_id=lecturer_id,
        change_type="rescheduled",
        from_json=before,
        to_json={
            "starts_at": _aware(starts_at).isoformat(),
            "ends_at": _aware(ends_at).isoformat(),
        },
        reason=reason,
    ))
    db.commit()
    db.refresh(event_class)

    # Reschedule reminders, then notify.
    from app.models.event_governance import EventReminder

    db.query(EventReminder).filter(
        EventReminder.detail == f"class:{class_id}",
        EventReminder.status == "scheduled",
    ).delete(synchronize_session=False)
    db.commit()
    schedule_class_reminders(db, event_class=event_class)

    _notify_cohort(
        db,
        event_class=event_class,
        subject=f"Class rescheduled: {event_class.title}",
        body=(
            f"{event_class.title} has moved to "
            f"{_aware(event_class.starts_at):%Y-%m-%d %H:%M}."
            + (f" Reason: {reason}" if reason else "")
        ),
        event_key="event.class_rescheduled",
        notification_kind=(
            "class_emergency_reschedule" if emergency else "class_rescheduled"
        ),
    )
    return event_class


def cancel_class(
    db: Session, *, class_id: str, lecturer_id: str, reason: str,
) -> EventClass:
    event_class = db.query(EventClass).filter(EventClass.id == class_id).first()
    if not event_class:
        raise EventClassError("Class not found.", 404)
    if event_class.lecturer_id != lecturer_id:
        raise EventClassError("Only the lecturer may cancel this class.", 403)
    if event_class.status == "cancelled":
        return event_class

    event_class.status = "cancelled"
    event_class.cancellation_reason = reason
    event_class.cancelled_at = _now()

    from app.models.event_governance import EventReminder

    db.query(EventReminder).filter(
        EventReminder.detail == f"class:{class_id}",
        EventReminder.status == "scheduled",
    ).update({"status": "cancelled"}, synchronize_session=False)

    db.add(ClassChangeAudit(
        class_id=class_id,
        actor_id=lecturer_id,
        change_type="cancelled",
        from_json=None,
        to_json=None,
        reason=reason,
    ))
    db.commit()
    db.refresh(event_class)

    _notify_cohort(
        db,
        event_class=event_class,
        subject=f"Class cancelled: {event_class.title}",
        body=f"{event_class.title} has been cancelled. Reason: {reason}",
        event_key="event.class_cancelled",
        notification_kind="class_cancelled",
    )
    return event_class


# ============================================================================
# Attendance (webhook-driven)
# ============================================================================

def _class_duration_seconds(event_class: EventClass) -> int:
    delta = _aware(event_class.ends_at) - _aware(event_class.starts_at)
    return max(int(delta.total_seconds()), 0)


def _classify(total_seconds: int, scheduled_seconds: int) -> str:
    if scheduled_seconds <= 0:
        return "minimal" if total_seconds > 0 else "not_attended"
    ratio = total_seconds / scheduled_seconds
    if ratio >= FULL_THRESHOLD:
        return "full"
    if ratio >= PARTIAL_THRESHOLD:
        return "partial"
    return "minimal"


def _get_or_create_class_attendance(
    db: Session, *, class_id: str, user_id: str,
) -> ClassAttendance:
    row = (
        db.query(ClassAttendance)
        .filter(
            ClassAttendance.class_id == class_id,
            ClassAttendance.user_id == user_id,
        )
        .first()
    )
    if row:
        return row
    row = ClassAttendance(
        class_id=class_id,
        user_id=user_id,
        total_duration_seconds=0,
        session_count=0,
        classification="not_attended",
    )
    db.add(row)
    db.flush()
    return row


def record_class_join(
    db: Session, *, class_id: str, user_id: str,
    joined_at: datetime | None = None,
    provider_participant_ref: str | None = None,
    via_platform: bool = True,
) -> ClassAttendance:
    event_class = db.query(EventClass).filter(EventClass.id == class_id).first()
    if not event_class:
        raise EventClassError("Class not found.", 404)

    ts = joined_at or _now()
    disposition = join_disposition(event_class, now=ts)
    if disposition == "closed":
        raise EventClassError(
            "The join window for this class is closed.", 409,
        )

    attendance = _get_or_create_class_attendance(
        db, class_id=class_id, user_id=user_id,
    )
    if via_platform:
        attendance.joined_via_platform = True

    db.add(ClassAttendanceHeartbeat(
        attendance_id=attendance.id,
        class_id=class_id,
        joined_at=ts,
        provider_participant_ref=provider_participant_ref,
    ))
    if not attendance.first_joined_at:
        attendance.first_joined_at = ts

    db.commit()
    db.refresh(attendance)
    return attendance


def record_class_leave(
    db: Session, *, class_id: str, user_id: str,
    left_at: datetime | None = None,
) -> ClassAttendance:
    attendance = _get_or_create_class_attendance(
        db, class_id=class_id, user_id=user_id,
    )
    open_hb = (
        db.query(ClassAttendanceHeartbeat)
        .filter(
            ClassAttendanceHeartbeat.attendance_id == attendance.id,
            ClassAttendanceHeartbeat.left_at.is_(None),
        )
        .order_by(ClassAttendanceHeartbeat.joined_at.desc())
        .first()
    )
    if not open_hb:
        db.commit()
        db.refresh(attendance)
        return attendance

    ts = left_at or _now()
    open_hb.left_at = ts
    open_hb.duration_seconds = max(
        int((_aware(ts) - _aware(open_hb.joined_at)).total_seconds()), 0,
    )
    attendance.total_duration_seconds += open_hb.duration_seconds
    attendance.session_count += 1
    attendance.last_left_at = ts

    event_class = (
        db.query(EventClass).filter(EventClass.id == class_id).first()
    )
    attendance.classification = _classify(
        attendance.total_duration_seconds,
        _class_duration_seconds(event_class) if event_class else 0,
    )
    db.commit()
    db.refresh(attendance)
    return attendance


def list_class_attendance(
    db: Session, *, class_id: str, limit: int = 200, offset: int = 0,
) -> list[ClassAttendance]:
    return (
        db.query(ClassAttendance)
        .filter(ClassAttendance.class_id == class_id)
        .order_by(ClassAttendance.total_duration_seconds.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def mark_class_completed(db: Session, *, class_id: str) -> EventClass:
    event_class = db.query(EventClass).filter(EventClass.id == class_id).first()
    if not event_class:
        raise EventClassError("Class not found.", 404)
    event_class.status = "completed"
    event_class.completed_at = _now()
    db.add(ClassChangeAudit(
        class_id=class_id,
        actor_id=None,
        change_type="completed",
        from_json=None,
        to_json=None,
        reason="Session ended.",
    ))
    db.commit()
    db.refresh(event_class)
    return event_class
