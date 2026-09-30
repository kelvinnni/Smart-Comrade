"""
Events — advertising and listing module.

An Event is a listing. It is NOT a registration system. There is no
mandatory RSVP. What does exist:

  - A listing that is either free (educational) or paid (commercial).
  - Free listings expire 30 days after approval.
  - Paid listings stay live while their EventAdvertisement is active.
  - Optional capacity — the join endpoint refuses once full.
  - Attendance, aggregated from provider webhooks. The platform never
    watches video; it receives join/leave timestamps from Zoom, Google
    Meet, or Jitsi and sums them into per-user durations.
  - Q&A questions with upvotes.
  - Live polls.
  - Recordings, received as provider callbacks.

Scope:
  free  → institution only (enforced by check constraint)
  paid  → institution | county | national

Tables:
  1. events
  2. event_approvals
  3. event_approval_history
  4. event_attendance
  5. event_attendance_heartbeats
  6. event_questions
  7. event_question_upvotes
  8. event_polls
  9. event_poll_options
  10. event_poll_votes
  11. event_recordings
"""
from datetime import datetime

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer,
    String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Enumerations ───────────────────────────────────────────────────────
VALID_LISTING_TYPES = ("free", "paid")
VALID_EVENT_TYPES = (
    "seminar", "forum", "group_interchange", "trip", "business", "other",
)
VALID_SCOPE_TYPES = (
    "group", "school", "institution", "county", "regional", "national",
)
VALID_STATUSES = (
    "pending_approval", "approved", "rejected", "published",
    "hidden", "expired", "cancelled", "archived",
)
VALID_SOURCE_TYPES = ("forum", "project", "external_url")

VALID_APPROVAL_DECISIONS = ("approved", "rejected", "withdrawn")

VALID_MEETING_PROVIDERS = ("zoom", "google_meet", "jitsi", "manual")

VALID_ATTENDANCE_CLASSES = ("full", "partial", "minimal", "not_attended")

VALID_POLL_STATUSES = ("open", "closed")

VALID_RECORDING_TYPES = ("video", "audio", "transcript")

VALID_RECORDING_PUBLICATION = ("private", "participants", "public")


# ============================================================================
# 1. events
# ============================================================================

class Event(Base, UUIDMixin, TimestampMixin):
    """
    A published listing. The listing itself is the product.
    """
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint(
            f"listing_type IN ({','.join(repr(t) for t in VALID_LISTING_TYPES)})",
            name="ck_event_listing_type",
        ),
        CheckConstraint(
            f"event_type IN ({','.join(repr(t) for t in VALID_EVENT_TYPES)})",
            name="ck_event_type",
        ),
        CheckConstraint(
            f"scope_type IN ({','.join(repr(s) for s in VALID_SCOPE_TYPES)})",
            name="ck_event_scope_type",
        ),
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_STATUSES)})",
            name="ck_event_status",
        ),
        CheckConstraint(
            "listing_type != 'free' OR scope_type = 'institution'",
            name="ck_event_free_institution_only",
        ),
        CheckConstraint(
            "(scope_type = 'national' AND scope_ref_id IS NULL) OR "
            "(scope_type != 'national' AND scope_ref_id IS NOT NULL)",
            name="ck_event_scope_consistency",
        ),
        CheckConstraint(
            "(source_type IS NULL AND source_id IS NULL) OR "
            "(source_type IS NOT NULL AND source_id IS NOT NULL)",
            name="ck_event_source_consistency",
        ),
        CheckConstraint(
            "max_participants IS NULL OR max_participants > 0",
            name="ck_event_max_participants_positive",
        ),
        CheckConstraint(
            "meeting_provider IS NULL OR "
            f"meeting_provider IN ({','.join(repr(p) for p in VALID_MEETING_PROVIDERS)})",
            name="ck_event_meeting_provider",
        ),
        Index("ix_events_scope", "scope_type", "scope_ref_id"),
        Index("ix_events_status_published", "status", "published_at"),
        Index("ix_events_publisher", "publisher_id", "created_at"),
        Index("ix_events_source", "source_type", "source_id"),
        Index("ix_events_meeting", "meeting_provider", "meeting_id"),
        Index("ix_events_parent", "parent_event_id", "starts_at"),
        Index("ix_events_conference", "is_conference", "starts_at"),
    )

    publisher_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    listing_type: Mapped[str] = mapped_column(
        String(16), nullable=False, index=True,
    )
    event_type: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True,
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )
    ends_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    virtual_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Optional link to the underlying thing being advertised
    source_type: Mapped[str | None] = mapped_column(
        String(32), nullable=True,
    )
    source_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True,
    )

    scope_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default="institution", index=True,
    )
    scope_ref_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True,
    )

    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending_approval", index=True,
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True,
    )

    # Free events: set to published_at + 30 days
    # Paid events: NULL — managed by EventAdvertisement
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True,
    )

    # Set when a paid event hides after ad expiry; cleared on renewal
    hidden_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ------------------------------------------------------------------
    # Capacity + meeting provider
    # ------------------------------------------------------------------
    max_participants: Mapped[int | None] = mapped_column(
        Integer, nullable=True,
    )
    meeting_provider: Mapped[str | None] = mapped_column(
        String(16), nullable=True, index=True,
    )
    meeting_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True,
    )

    # ------------------------------------------------------------------
    # Conference / multi-session events
    # ------------------------------------------------------------------
    # A conference is the parent listing. Sessions are child events that
    # carry the same conference_id and an optional track_name, allowing
    # parallel tracks. A session is never independently approved; it
    # inherits the parent conference's approval state.
    is_conference: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True,
    )
    parent_event_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    track_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Groups sessions that belong to the same recurring series but are not
    # children of a conference listing.
    series_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True,
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    approvals: Mapped[list["EventApproval"]] = relationship(
        "EventApproval",
        back_populates="event",
        cascade="all, delete-orphan",
        order_by="EventApproval.submitted_at.desc()",
    )
    history: Mapped[list["EventApprovalHistory"]] = relationship(
        "EventApprovalHistory",
        back_populates="event",
        cascade="all, delete-orphan",
        order_by="EventApprovalHistory.created_at.asc()",
    )
    attendance: Mapped[list["EventAttendance"]] = relationship(
        "EventAttendance",
        cascade="all, delete-orphan",
    )
    questions: Mapped[list["EventQuestion"]] = relationship(
        "EventQuestion",
        cascade="all, delete-orphan",
    )
    polls: Mapped[list["EventPoll"]] = relationship(
        "EventPoll",
        cascade="all, delete-orphan",
    )
    recordings: Mapped[list["EventRecording"]] = relationship(
        "EventRecording",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Event {self.id} type={self.listing_type}/{self.event_type} "
            f"status={self.status}>"
        )


# ============================================================================
# 2. event_approvals
# ============================================================================

class EventApproval(Base, UUIDMixin, TimestampMixin):
    """
    One row per submission attempt.
    """
    __tablename__ = "event_approvals"
    __table_args__ = (
        CheckConstraint(
            "decision IS NULL OR "
            f"decision IN ({','.join(repr(d) for d in VALID_APPROVAL_DECISIONS)})",
            name="ck_event_approval_decision",
        ),
        Index("ix_event_approvals_event", "event_id", "submitted_at"),
        Index("ix_event_approvals_reviewer", "reviewer_id"),
        Index("ix_event_approvals_pending", "decision"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    submitter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )

    reviewer_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    decision: Mapped[str | None] = mapped_column(
        String(16), nullable=True, index=True,
    )
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    resubmission_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )

    event: Mapped[Event] = relationship("Event", back_populates="approvals")

    def __repr__(self) -> str:
        return (
            f"<EventApproval {self.id} event={self.event_id} "
            f"decision={self.decision}>"
        )


# ============================================================================
# 3. event_approval_history
# ============================================================================

class EventApprovalHistory(Base, UUIDMixin, TimestampMixin):
    """
    Append-only audit trail.
    """
    __tablename__ = "event_approval_history"
    __table_args__ = (
        Index("ix_event_history_event_created", "event_id", "created_at"),
        Index("ix_event_history_to_status", "to_status"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    approval_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("event_approvals.id", ondelete="SET NULL"),
        nullable=True,
    )

    actor_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    from_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    to_status: Mapped[str] = mapped_column(String(24), nullable=False)

    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    event: Mapped[Event] = relationship("Event", back_populates="history")

    def __repr__(self) -> str:
        return (
            f"<EventApprovalHistory {self.id} event={self.event_id} "
            f"{self.from_status}->{self.to_status}>"
        )


# ============================================================================
# 4. event_attendance
# ============================================================================

class EventAttendance(Base, UUIDMixin, TimestampMixin):
    """
    Aggregated attendance for one user at one event.
    """
    __tablename__ = "event_attendance"
    __table_args__ = (
        CheckConstraint(
            f"classification IN ({','.join(repr(c) for c in VALID_ATTENDANCE_CLASSES)})",
            name="ck_attendance_classification",
        ),
        CheckConstraint(
            "total_duration_seconds >= 0",
            name="ck_attendance_duration_nonnegative",
        ),
        CheckConstraint(
            "session_count >= 0",
            name="ck_attendance_session_count_nonnegative",
        ),
        Index("ix_attendance_event_user", "event_id", "user_id", unique=True),
        Index("ix_attendance_event_class", "event_id", "classification"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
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

    classification: Mapped[str] = mapped_column(
        String(16), nullable=False, default="minimal", index=True,
    )

    heartbeats: Mapped[list["EventAttendanceHeartbeat"]] = relationship(
        "EventAttendanceHeartbeat",
        back_populates="attendance",
        cascade="all, delete-orphan",
        order_by="EventAttendanceHeartbeat.joined_at.asc()",
    )

    def __repr__(self) -> str:
        return (
            f"<EventAttendance {self.id} event={self.event_id} "
            f"user={self.user_id} secs={self.total_duration_seconds}>"
        )


class EventAttendanceHeartbeat(Base, UUIDMixin, TimestampMixin):
    """
    One join/leave pair as reported by the meeting provider.
    """
    __tablename__ = "event_attendance_heartbeats"
    __table_args__ = (
        Index("ix_heartbeat_attendance", "attendance_id", "joined_at"),
        Index("ix_heartbeat_event_open", "event_id", "left_at"),
    )

    attendance_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_attendance.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    left_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    duration_seconds: Mapped[int | None] = mapped_column(
        Integer, nullable=True,
    )

    provider_participant_ref: Mapped[str | None] = mapped_column(
        String(128), nullable=True,
    )

    attendance: Mapped[EventAttendance] = relationship(
        "EventAttendance", back_populates="heartbeats",
    )

    def __repr__(self) -> str:
        return (
            f"<EventAttendanceHeartbeat {self.id} attendance={self.attendance_id} "
            f"secs={self.duration_seconds}>"
        )


# ============================================================================
# 5. event_questions
# ============================================================================

class EventQuestion(Base, UUIDMixin, TimestampMixin):
    """
    A question submitted during an event.
    """
    __tablename__ = "event_questions"
    __table_args__ = (
        Index("ix_question_event_created", "event_id", "created_at"),
        Index("ix_question_event_upvotes", "event_id", "upvote_count"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    author_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    body: Mapped[str] = mapped_column(Text, nullable=False)
    upvote_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )

    is_answered: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    answered_by_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    answered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    answer_body: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_hidden: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )

    upvotes: Mapped[list["EventQuestionUpvote"]] = relationship(
        "EventQuestionUpvote",
        back_populates="question",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<EventQuestion {self.id} event={self.event_id} "
            f"upvotes={self.upvote_count}>"
        )


class EventQuestionUpvote(Base, UUIDMixin, TimestampMixin):
    """
    One row per (question, voter).
    """
    __tablename__ = "event_question_upvotes"
    __table_args__ = (
        Index("ix_q_upvote_question_user", "question_id", "user_id", unique=True),
    )

    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_questions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    question: Mapped[EventQuestion] = relationship(
        "EventQuestion", back_populates="upvotes",
    )


# ============================================================================
# 6. event_polls
# ============================================================================

class EventPoll(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_polls"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_POLL_STATUSES)})",
            name="ck_poll_status",
        ),
        Index("ix_poll_event_status", "event_id", "status"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    creator_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    question: Mapped[str] = mapped_column(String(500), nullable=False)
    is_anonymous: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="open", index=True,
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    options: Mapped[list["EventPollOption"]] = relationship(
        "EventPollOption",
        back_populates="poll",
        cascade="all, delete-orphan",
        order_by="EventPollOption.order_index.asc()",
    )
    votes: Mapped[list["EventPollVote"]] = relationship(
        "EventPollVote",
        back_populates="poll",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<EventPoll {self.id} event={self.event_id} status={self.status}>"


class EventPollOption(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_poll_options"
    __table_args__ = (
        Index("ix_poll_option_poll_order", "poll_id", "order_index"),
    )

    poll_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_polls.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    poll: Mapped[EventPoll] = relationship("EventPoll", back_populates="options")

    def __repr__(self) -> str:
        return f"<EventPollOption {self.id} label={self.label!r}>"


class EventPollVote(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_poll_votes"
    __table_args__ = (
        Index("ix_poll_vote_poll_user", "poll_id", "user_id", unique=True),
    )

    poll_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_polls.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    option_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("event_poll_options.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    poll: Mapped[EventPoll] = relationship("EventPoll", back_populates="votes")

    def __repr__(self) -> str:
        return f"<EventPollVote {self.id} poll={self.poll_id}>"


# ============================================================================
# 7. event_recordings
# ============================================================================

class EventRecording(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "event_recordings"
    __table_args__ = (
        CheckConstraint(
            f"recording_type IN ({','.join(repr(t) for t in VALID_RECORDING_TYPES)})",
            name="ck_recording_type",
        ),
        CheckConstraint(
            f"publication IN ({','.join(repr(p) for p in VALID_RECORDING_PUBLICATION)})",
            name="ck_recording_publication",
        ),
        Index("ix_recording_event", "event_id", "created_at"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    recording_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default="video",
    )
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    provider_recording_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True,
    )

    duration_seconds: Mapped[int | None] = mapped_column(
        Integer, nullable=True,
    )
    file_size_bytes: Mapped[int | None] = mapped_column(
        Integer, nullable=True,
    )

    publication: Mapped[str] = mapped_column(
        String(16), nullable=False, default="participants",
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    def __repr__(self) -> str:
        return f"<EventRecording {self.id} event={self.event_id} type={self.recording_type}>"