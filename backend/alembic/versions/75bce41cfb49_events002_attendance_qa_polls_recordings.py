"""events002 — attendance, Q&A, polls, recordings.

Revision ID: 75bce41cfb49
Revises: events001
Create Date: 2026-09-25
"""
from alembic import op
import sqlalchemy as sa


revision = "75bce41cfb49"
down_revision = "events001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # events: add capacity + meeting provider columns
    # ------------------------------------------------------------------
    op.add_column("events", sa.Column("max_participants", sa.Integer(), nullable=True))
    op.add_column("events", sa.Column("meeting_provider", sa.String(length=16), nullable=True))
    op.add_column("events", sa.Column("meeting_id", sa.String(length=128), nullable=True))
    op.create_index("ix_events_meeting", "events", ["meeting_provider", "meeting_id"])
    op.create_check_constraint(
        "ck_event_max_participants_positive",
        "events",
        "max_participants IS NULL OR max_participants > 0",
    )
    op.create_check_constraint(
        "ck_event_meeting_provider",
        "events",
        "meeting_provider IS NULL OR meeting_provider IN ('zoom','google_meet','jitsi','manual')",
    )

    # ------------------------------------------------------------------
    # event_attendance
    # ------------------------------------------------------------------
    op.create_table(
        "event_attendance",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("event_id", sa.String(length=36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("user_id", sa.String(length=36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("total_duration_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("session_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("first_joined_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_left_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("classification", sa.String(length=16), nullable=False, server_default="minimal", index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.CheckConstraint(
            "classification IN ('full','partial','minimal','not_attended')",
            name="ck_attendance_classification",
        ),
        sa.CheckConstraint("total_duration_seconds >= 0", name="ck_attendance_duration_nonnegative"),
        sa.CheckConstraint("session_count >= 0", name="ck_attendance_session_count_nonnegative"),
    )
    op.create_index("ix_attendance_event_user", "event_attendance", ["event_id", "user_id"], unique=True)
    op.create_index("ix_attendance_event_class", "event_attendance", ["event_id", "classification"])

    # ------------------------------------------------------------------
    # event_attendance_heartbeats
    # ------------------------------------------------------------------
    op.create_table(
        "event_attendance_heartbeats",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("attendance_id", sa.String(length=36),
                  sa.ForeignKey("event_attendance.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("event_id", sa.String(length=36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("left_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("provider_participant_ref", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_heartbeat_attendance", "event_attendance_heartbeats", ["attendance_id", "joined_at"])
    op.create_index("ix_heartbeat_event_open", "event_attendance_heartbeats", ["event_id", "left_at"])

    # ------------------------------------------------------------------
    # event_questions
    # ------------------------------------------------------------------
    op.create_table(
        "event_questions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("event_id", sa.String(length=36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("author_id", sa.String(length=36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("upvote_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_answered", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("answered_by_id", sa.String(length=36),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("answer_body", sa.Text(), nullable=True),
        sa.Column("is_hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_question_event_created", "event_questions", ["event_id", "created_at"])
    op.create_index("ix_question_event_upvotes", "event_questions", ["event_id", "upvote_count"])

    # ------------------------------------------------------------------
    # event_question_upvotes
    # ------------------------------------------------------------------
    op.create_table(
        "event_question_upvotes",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("question_id", sa.String(length=36),
                  sa.ForeignKey("event_questions.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("user_id", sa.String(length=36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_q_upvote_question_user", "event_question_upvotes", ["question_id", "user_id"], unique=True)

    # ------------------------------------------------------------------
    # event_polls
    # ------------------------------------------------------------------
    op.create_table(
        "event_polls",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("event_id", sa.String(length=36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("creator_id", sa.String(length=36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("question", sa.String(length=500), nullable=False),
        sa.Column("is_anonymous", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="open", index=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.CheckConstraint("status IN ('open','closed')", name="ck_poll_status"),
    )
    op.create_index("ix_poll_event_status", "event_polls", ["event_id", "status"])

    # ------------------------------------------------------------------
    # event_poll_options
    # ------------------------------------------------------------------
    op.create_table(
        "event_poll_options",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("poll_id", sa.String(length=36),
                  sa.ForeignKey("event_polls.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_poll_option_poll_order", "event_poll_options", ["poll_id", "order_index"])

    # ------------------------------------------------------------------
    # event_poll_votes
    # ------------------------------------------------------------------
    op.create_table(
        "event_poll_votes",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("poll_id", sa.String(length=36),
                  sa.ForeignKey("event_polls.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("option_id", sa.String(length=36),
                  sa.ForeignKey("event_poll_options.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("user_id", sa.String(length=36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_poll_vote_poll_user", "event_poll_votes", ["poll_id", "user_id"], unique=True)

    # ------------------------------------------------------------------
    # event_recordings
    # ------------------------------------------------------------------
    op.create_table(
        "event_recordings",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("event_id", sa.String(length=36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("recording_type", sa.String(length=16), nullable=False, server_default="video"),
        sa.Column("url", sa.String(length=1000), nullable=False),
        sa.Column("provider_recording_id", sa.String(length=255), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("publication", sa.String(length=16), nullable=False, server_default="participants"),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.CheckConstraint("recording_type IN ('video','audio','transcript')", name="ck_recording_type"),
        sa.CheckConstraint("publication IN ('private','participants','public')", name="ck_recording_publication"),
    )
    op.create_index("ix_recording_event", "event_recordings", ["event_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_recording_event", table_name="event_recordings")
    op.drop_table("event_recordings")

    op.drop_index("ix_poll_vote_poll_user", table_name="event_poll_votes")
    op.drop_table("event_poll_votes")

    op.drop_index("ix_poll_option_poll_order", table_name="event_poll_options")
    op.drop_table("event_poll_options")

    op.drop_index("ix_poll_event_status", table_name="event_polls")
    op.drop_table("event_polls")

    op.drop_index("ix_q_upvote_question_user", table_name="event_question_upvotes")
    op.drop_table("event_question_upvotes")

    op.drop_index("ix_question_event_upvotes", table_name="event_questions")
    op.drop_index("ix_question_event_created", table_name="event_questions")
    op.drop_table("event_questions")

    op.drop_index("ix_heartbeat_event_open", table_name="event_attendance_heartbeats")
    op.drop_index("ix_heartbeat_attendance", table_name="event_attendance_heartbeats")
    op.drop_table("event_attendance_heartbeats")

    op.drop_index("ix_attendance_event_class", table_name="event_attendance")
    op.drop_index("ix_attendance_event_user", table_name="event_attendance")
    op.drop_table("event_attendance")

    op.drop_constraint("ck_event_meeting_provider", "events", type_="check")
    op.drop_constraint("ck_event_max_participants_positive", "events", type_="check")
    op.drop_index("ix_events_meeting", table_name="events")
    op.drop_column("events", "meeting_id")
    op.drop_column("events", "meeting_provider")
    op.drop_column("events", "max_participants")