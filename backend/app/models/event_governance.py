"""
Events governance + participant-directed communication.

Per-region national approval:
  A national event is approved independently by each region. A rejection
  in one region does not block another; the event publishes to the
  regions that approved and stays invisible to those that did not.

Eligibility rules:
  Beyond scope, an event may declare who is eligible (institution,
  course, unit, group, academic year, user type). Rules are additive
  filters; when any required rule fails the user is not eligible.

Reminders + notification lifecycle:
  Reminders fire at 24h, 1h and 15m before the event. Every lifecycle
  notification (registration confirmation - which does not exist by
  design, so this is attendance-confirmation and the rest) is recorded
  in an append-only log so the fan-out is auditable.

Participant-directed communication:
  The organiser may send a message to the event's audience without
  exposing the audience list back to the organiser.

Tables:
  1. event_national_region_approvals
  2. event_eligibility_rules
  3. event_reminders
  4. event_notification_log
  5. event_participant_messages
  6. event_participant_message_recipients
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
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


VALID_REGION_DECISIONS = ("approved", "rejected", "pending")

VALID_ELIGIBILITY_RULE_TYPES = (
    "institution", "county", "course", "unit", "group",
    "academic_year", "semester", "user_type",
)

VALID_REMINDER_TYPES = ("24h", "1h", "15m", "custom")
VALID_REMINDER_STATUSES = ("scheduled", "sent", "skipped", "cancelled")

VALID_NOTIFICATION_KINDS = (
    "event_published", "event_approved", "event_rejected", "event_changed",
    "event_cancelled", "capacity_reached", "attendance_confirmed",
    "attendance_summary", "recording_available", "recording_expiring",
    "recording_removed", "question_answered", "poll_opened",
    "poll_results", "reminder", "class_scheduled", "class_rescheduled",
    "class_cancelled", "class_emergency_reschedule",
)

VALID_MESSAGE_AUDIENCES = ("all", "attendees", "scope", "eligible")


# ============================================================================
# 1. event_national_region_approvals
# ============================================================================

class EventNationalRegionApproval(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_national_region_approvals"
    __table_args__ = (
        CheckConstraint(
            f"decision IN ({','.join(repr(d) for d in VALID_REGION_DECISIONS)})",
            name="ck_region_approval_decision",
        ),
        Index(
            "ix_region_approval_event_region", "event_id", "region_id",
            unique=True,
        ),
        Index("ix_region_approval_region_decision", "region_id", "decision"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    region_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("regions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    decision: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", index=True,
    )
    reviewer_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<EventNationalRegionApproval event={self.event_id} "
            f"region={self.region_id} decision={self.decision}>"
        )


# ============================================================================
# 2. event_eligibility_rules
# ============================================================================

class EventEligibilityRule(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_eligibility_rules"
    __table_args__ = (
        CheckConstraint(
            f"rule_type IN ({','.join(repr(t) for t in VALID_ELIGIBILITY_RULE_TYPES)})",
            name="ck_eligibility_rule_type",
        ),
        Index("ix_eligibility_rule_event", "event_id"),
        Index("ix_eligibility_rule_type_ref", "rule_type", "rule_ref_id"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    rule_type: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    # Some rules are value-bearing (user_type=lecturer) and carry no ref.
    rule_value: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rule_ref_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    is_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, index=True,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<EventEligibilityRule {self.rule_type} "
            f"value={self.rule_value!r} ref={self.rule_ref_id}>"
        )


# ============================================================================
# 3. event_reminders
# ============================================================================

class EventReminder(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_reminders"
    __table_args__ = (
        CheckConstraint(
            f"reminder_type IN ({','.join(repr(t) for t in VALID_REMINDER_TYPES)})",
            name="ck_event_reminder_type",
        ),
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_REMINDER_STATUSES)})",
            name="ck_event_reminder_status",
        ),
        Index("ix_event_reminder_due", "status", "scheduled_for"),
        Index("ix_event_reminder_event_user", "event_id", "user_id"),
    )

    # Nullable: class reminders are not tied to an event row; they carry
    # `detail = "class:<id>"` instead.
    event_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    reminder_type: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    scheduled_for: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="scheduled", index=True,
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<EventReminder {self.reminder_type} event={self.event_id} "
            f"status={self.status}>"
        )


# ============================================================================
# 4. event_notification_log  (append-only)
# ============================================================================

class EventNotificationLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_notification_log"
    __table_args__ = (
        CheckConstraint(
            f"notification_kind IN "
            f"({','.join(repr(k) for k in VALID_NOTIFICATION_KINDS)})",
            name="ck_event_notification_kind",
        ),
        Index("ix_event_notification_event_kind", "event_id", "notification_kind"),
        Index("ix_event_notification_user", "user_id", "created_at"),
    )

    event_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    notification_kind: Mapped[str] = mapped_column(
        String(40), nullable=False, index=True,
    )
    channel: Mapped[str | None] = mapped_column(String(24), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<EventNotificationLog {self.notification_kind} "
            f"event={self.event_id}>"
        )


# ============================================================================
# 5. event_participant_messages
# ============================================================================

class EventParticipantMessage(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_participant_messages"
    __table_args__ = (
        CheckConstraint(
            f"audience IN ({','.join(repr(a) for a in VALID_MESSAGE_AUDIENCES)})",
            name="ck_event_message_audience",
        ),
        Index("ix_event_message_event_created", "event_id", "created_at"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    sender_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    audience: Mapped[str] = mapped_column(
        String(16), nullable=False, default="attendees", index=True,
    )
    recipient_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )

    def __repr__(self) -> str:
        return (
            f"<EventParticipantMessage {self.id} event={self.event_id} "
            f"audience={self.audience}>"
        )


class EventParticipantMessageRecipient(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_participant_message_recipients"
    __table_args__ = (
        Index(
            "ix_event_message_recipient_message_user",
            "message_id", "user_id", unique=True,
        ),
    )

    message_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_participant_messages.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    def __repr__(self) -> str:
        return f"<EventParticipantMessageRecipient message={self.message_id} user={self.user_id}>"
