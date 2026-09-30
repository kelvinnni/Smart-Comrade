"""
The class face of the Events module.

A class is created by a verified lecturer, bound to a unit, visible only
to the unit's cohort, and running the length of a semester. It is NOT
approved per-class and it is NOT priced at the event tier.

Gate (both required):
  1. the lecturer's institutional email is verified
  2. the lecturer holds a verified affiliation to the institution that
     owns the unit

A verified lecturer teaching within their own unit needs no further
approval. The class service then enforces:

  Scheduling envelope   start >= 07:00, end <= 20:00, 60 <= mins <= 180
  Lead time             >= 4 hours before start (reschedules too)
  Emergency override    below 4 hours allowed with a mandatory reason
  Join window           opens 15 min early; free join first 10 min;
                        late 10-30 min; closes at 30 min or half session

Consent bridge:
  Unit Instructor Mode  lecturer is the unit's instructor -> full
                        attendance visible, no opt-in, student informed
  Seminar Mode          attendance count-only; individual identity shared
                        only if the student opts in, per field, within a
                        72-hour window, and is revocable

Tables:
  1. unit_instructor_assignments
  2. event_classes
  3. class_attendance
  4. class_attendance_heartbeats
  5. class_attendance_consents
  6. class_change_audit
  7. class_schedule_conflicts
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Enumerations ───────────────────────────────────────────────────────
VALID_CLASS_STATUSES = (
    "scheduled", "rescheduled", "live", "completed", "cancelled",
)
VALID_CLASS_CONSENT_MODES = ("unit_instructor", "seminar")
VALID_ATTENDANCE_CLASSES = ("full", "partial", "minimal", "not_attended")
VALID_CONSENT_STATUSES = ("pending", "shared", "withdrawn", "expired")
VALID_CONFLICT_TYPES = (
    "lecturer_double_booking", "student_class_clash",
    "assessment_clash", "exam_period_clash",
)
VALID_CONFLICT_SEVERITIES = ("hard_block", "warn", "info")

# Scheduling envelope (the essay calls these the class's shape)
CLASS_MIN_DURATION_MINUTES = 60
CLASS_MAX_DURATION_MINUTES = 180
CLASS_EARLIEST_START_HOUR = 7
CLASS_LATEST_END_HOUR = 20
CLASS_LEAD_TIME_HOURS = 4

# Join window
JOIN_WINDOW_OPENS_MINUTES_BEFORE = 15
FREE_JOIN_MINUTES = 10
LATE_JOIN_LIMIT_MINUTES = 30

# Consent window for seminar-mode identity sharing
SEMINAR_CONSENT_WINDOW_HOURS = 72


VALID_INSTRUCTOR_ASSIGNMENT_STATUSES = ("active", "ended")


# ============================================================================
# 1. unit_instructor_assignments
# ============================================================================

class UnitInstructorAssignment(Base, UUIDMixin, TimestampMixin):
    """
    The recorded affiliation between a lecturer and a unit — the class
    face's second gate, alongside a verified institutional email.

    When an active assignment exists the lecturer is the unit's
    instructor and classes they run for that unit default to Unit
    Instructor Mode. Without it they can still run a class, but it is a
    seminar and attendance defaults to count-only.
    """
    __tablename__ = "unit_instructor_assignments"
    __table_args__ = (
        CheckConstraint(
            f"status IN "
            f"({','.join(repr(s) for s in VALID_INSTRUCTOR_ASSIGNMENT_STATUSES)})",
            name="ck_unit_instructor_status",
        ),
        UniqueConstraint(
            "unit_id", "lecturer_id",
            name="uq_unit_instructor_unit_lecturer",
        ),
        Index("ix_unit_instructor_lecturer", "lecturer_id", "status"),
        Index("ix_unit_instructor_unit", "unit_id", "status"),
    )

    unit_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("units.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    lecturer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    institution_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="active", index=True,
    )
    assigned_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<UnitInstructorAssignment unit={self.unit_id} "
            f"lecturer={self.lecturer_id} status={self.status}>"
        )


# ============================================================================
# 2. event_classes
# ============================================================================

class EventClass(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_classes"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_CLASS_STATUSES)})",
            name="ck_class_status",
        ),
        CheckConstraint(
            f"consent_mode IN ({','.join(repr(m) for m in VALID_CLASS_CONSENT_MODES)})",
            name="ck_class_consent_mode",
        ),
        CheckConstraint(
            "ends_at > starts_at", name="ck_class_time_order",
        ),
        CheckConstraint(
            "reschedule_count >= 0", name="ck_class_reschedule_count",
        ),
        Index("ix_class_lecturer_start", "lecturer_id", "starts_at"),
        Index("ix_class_unit_start", "unit_id", "starts_at"),
        Index("ix_class_status_start", "status", "starts_at"),
        Index("ix_class_meeting", "meeting_provider", "meeting_id"),
    )

    lecturer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    unit_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("units.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    institution_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    semester_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("semesters.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )
    ends_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )

    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    virtual_link: Mapped[str | None] = mapped_column(String(500), nullable=True)
    meeting_provider: Mapped[str | None] = mapped_column(
        String(16), nullable=True, index=True,
    )
    meeting_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True,
    )

    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="scheduled", index=True,
    )

    # unit_instructor | seminar
    consent_mode: Mapped[str] = mapped_column(
        String(20), nullable=False, default="seminar", index=True,
    )

    # Emergency scheduling (below the 4-hour floor)
    is_emergency: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    emergency_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    reschedule_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    attendance: Mapped[list["ClassAttendance"]] = relationship(
        "ClassAttendance",
        back_populates="event_class",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<EventClass {self.id} unit={self.unit_id} "
            f"status={self.status} mode={self.consent_mode}>"
        )


# ============================================================================
# 2. class_attendance
# ============================================================================

class ClassAttendance(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "class_attendance"
    __table_args__ = (
        CheckConstraint(
            f"classification IN ({','.join(repr(c) for c in VALID_ATTENDANCE_CLASSES)})",
            name="ck_class_attendance_classification",
        ),
        CheckConstraint(
            "total_duration_seconds >= 0",
            name="ck_class_attendance_duration_nonnegative",
        ),
        CheckConstraint(
            "session_count >= 0",
            name="ck_class_attendance_sessions_nonnegative",
        ),
        Index("ix_class_attendance_class_user", "class_id", "user_id", unique=True),
        Index("ix_class_attendance_class_classification", "class_id", "classification"),
    )

    class_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_classes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    total_duration_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )
    session_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )
    first_joined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    last_left_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    # Whether the participant joined through the platform or pasted the
    # provider URL. Recorded for honesty, never used to exclude.
    joined_via_platform: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
    )
    classification: Mapped[str] = mapped_column(
        String(16), nullable=False, default="not_attended", index=True,
    )

    event_class: Mapped[EventClass] = relationship(
        "EventClass", back_populates="attendance",
    )
    heartbeats: Mapped[list["ClassAttendanceHeartbeat"]] = relationship(
        "ClassAttendanceHeartbeat",
        back_populates="attendance",
        cascade="all, delete-orphan",
        order_by="ClassAttendanceHeartbeat.joined_at.asc()",
    )

    def __repr__(self) -> str:
        return (
            f"<ClassAttendance {self.id} class={self.class_id} "
            f"user={self.user_id} secs={self.total_duration_seconds}>"
        )


class ClassAttendanceHeartbeat(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "class_attendance_heartbeats"
    __table_args__ = (
        Index("ix_class_heartbeat_attendance", "attendance_id", "joined_at"),
        Index("ix_class_heartbeat_class_open", "class_id", "left_at"),
    )

    attendance_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("class_attendance.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    class_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_classes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    left_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    provider_participant_ref: Mapped[str | None] = mapped_column(
        String(128), nullable=True,
    )

    attendance: Mapped[ClassAttendance] = relationship(
        "ClassAttendance", back_populates="heartbeats",
    )

    def __repr__(self) -> str:
        return f"<ClassAttendanceHeartbeat {self.id} secs={self.duration_seconds}>"


# ============================================================================
# 3. class_attendance_consents
# ============================================================================

class ClassAttendanceConsent(Base, UUIDMixin, TimestampMixin):
    """
    The consent bridge, per class, per student, per lecturer.

    In Unit Instructor Mode a consent row is created automatically with
    every field shared and status='shared' (the teaching relationship
    already justifies visibility). In Seminar Mode a row starts
    status='pending' with nothing shared, and the student opts in field
    by field within the 72-hour window.
    """
    __tablename__ = "class_attendance_consents"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_CONSENT_STATUSES)})",
            name="ck_class_consent_status",
        ),
        Index("ix_class_consent_class_student", "class_id", "student_id", unique=True),
        Index("ix_class_consent_lecturer_status", "lecturer_id", "status"),
        Index("ix_class_consent_window", "consent_window_expires_at"),
    )

    class_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_classes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    lecturer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", index=True,
    )

    share_name: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    share_email: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    share_registration_number: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    # Required only when share_registration_number is True
    institutional_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    consent_window_expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    shared_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<ClassAttendanceConsent class={self.class_id} "
            f"student={self.student_id} status={self.status}>"
        )


# ============================================================================
# 4. class_change_audit  (append-only)
# ============================================================================

class ClassChangeAudit(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "class_change_audit"
    __table_args__ = (
        Index("ix_class_audit_class_created", "class_id", "created_at"),
    )

    class_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_classes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    actor_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    change_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    from_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    to_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<ClassChangeAudit {self.change_type} class={self.class_id}>"


# ============================================================================
# 5. class_schedule_conflicts
# ============================================================================

class ClassScheduleConflict(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "class_schedule_conflicts"
    __table_args__ = (
        CheckConstraint(
            f"conflict_type IN ({','.join(repr(t) for t in VALID_CONFLICT_TYPES)})",
            name="ck_class_conflict_type",
        ),
        CheckConstraint(
            f"severity IN ({','.join(repr(s) for s in VALID_CONFLICT_SEVERITIES)})",
            name="ck_class_conflict_severity",
        ),
        Index("ix_class_conflict_class", "class_id"),
        Index("ix_class_conflict_user", "affected_user_id", "conflict_type"),
    )

    class_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_classes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    # The other class/assessment involved, when applicable.
    related_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    conflict_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    affected_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<ClassScheduleConflict {self.conflict_type} "
            f"severity={self.severity} class={self.class_id}>"
        )
