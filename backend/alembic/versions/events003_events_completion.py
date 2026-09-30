"""Events module — completion: class face, governance, participant
communication, provider integration, hosting economics and consent.

Revision ID: events003
Revises: 75bce41cfb49
Create Date: 2026-09-27

Prior events migrations:
  events001        events, event_approvals, event_approval_history
  75bce41cfb49     events capacity + meeting columns, and the eight
                   participation tables (attendance, Q&A, polls,
                   recordings)

This migration adds what remains:

  A. extends the `events` table with the conference columns
     (is_conference, parent_event_id, track_name, series_id), widens the
     scope check constraint from three levels to six, and adds the
     parent/conference indexes.

  B. the class face (7 tables)

  C. governance + participant communication (6 tables)

  D. provider integration + hosting + recording consent (4 tables)
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "events003"
down_revision = "75bce41cfb49"
branch_labels = None
depends_on = None


def _ts_cols():
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(), onupdate=sa.func.now()),
    ]


def upgrade() -> None:
    # ========================================================================
    # A. Extend `events` with the conference columns + six scope levels
    # ========================================================================
    op.add_column("events", sa.Column("series_id", sa.String(36), nullable=True))
    op.add_column("events", sa.Column("track_name", sa.String(120), nullable=True))
    op.add_column("events", sa.Column(
        "parent_event_id", sa.String(36),
        sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=True,
    ))
    op.add_column("events", sa.Column(
        "is_conference", sa.Boolean(), nullable=False, server_default=sa.false(),
    ))

    op.create_index("ix_events_parent", "events",
                    ["parent_event_id", "starts_at"])
    op.create_index("ix_events_conference", "events",
                    ["is_conference", "starts_at"])

    # Scope constraint: three levels -> six.
    op.drop_constraint("ck_event_scope_type", "events", type_="check")
    op.create_check_constraint(
        "ck_event_scope_type", "events",
        "scope_type IN ('group','school','institution','county',"
        "'regional','national')",
    )

    # ========================================================================
    # B. Class face
    # ========================================================================
    op.create_table(
        "unit_instructor_assignments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("unit_id", sa.String(36),
                  sa.ForeignKey("units.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("lecturer_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("institution_id", sa.String(36),
                  sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="active", index=True),
        sa.Column("assigned_by", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint("status IN ('active','ended')",
                           name="ck_unit_instructor_status"),
        sa.UniqueConstraint("unit_id", "lecturer_id",
                            name="uq_unit_instructor_unit_lecturer"),
    )
    op.create_index("ix_unit_instructor_lecturer", "unit_instructor_assignments",
                    ["lecturer_id", "status"])
    op.create_index("ix_unit_instructor_unit", "unit_instructor_assignments",
                    ["unit_id", "status"])

    op.create_table(
        "event_classes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("lecturer_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("unit_id", sa.String(36),
                  sa.ForeignKey("units.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("institution_id", sa.String(36),
                  sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("semester_id", sa.String(36),
                  sa.ForeignKey("semesters.id", ondelete="SET NULL"),
                  nullable=True, index=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False,
                  index=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("virtual_link", sa.String(500), nullable=True),
        sa.Column("meeting_provider", sa.String(16), nullable=True, index=True),
        sa.Column("meeting_id", sa.String(128), nullable=True, index=True),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="scheduled", index=True),
        sa.Column("consent_mode", sa.String(20), nullable=False,
                  server_default="seminar", index=True),
        sa.Column("is_emergency", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("emergency_reason", sa.Text(), nullable=True),
        sa.Column("reschedule_count", sa.Integer(), nullable=False,
                  server_default="0"),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "status IN ('scheduled','rescheduled','live','completed',"
            "'cancelled')",
            name="ck_class_status"),
        sa.CheckConstraint(
            "consent_mode IN ('unit_instructor','seminar')",
            name="ck_class_consent_mode"),
        sa.CheckConstraint("ends_at > starts_at", name="ck_class_time_order"),
        sa.CheckConstraint("reschedule_count >= 0", name="ck_class_reschedule_count"),
    )
    op.create_index("ix_class_lecturer_start", "event_classes",
                    ["lecturer_id", "starts_at"])
    op.create_index("ix_class_unit_start", "event_classes",
                    ["unit_id", "starts_at"])
    op.create_index("ix_class_status_start", "event_classes",
                    ["status", "starts_at"])
    op.create_index("ix_class_meeting", "event_classes",
                    ["meeting_provider", "meeting_id"])

    op.create_table(
        "class_attendance",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("class_id", sa.String(36),
                  sa.ForeignKey("event_classes.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("user_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("total_duration_seconds", sa.Integer(), nullable=False,
                  server_default="0"),
        sa.Column("session_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("first_joined_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_left_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("joined_via_platform", sa.Boolean(), nullable=False,
                  server_default=sa.true()),
        sa.Column("classification", sa.String(16), nullable=False,
                  server_default="not_attended", index=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "classification IN ('full','partial','minimal','not_attended')",
            name="ck_class_attendance_classification"),
        sa.CheckConstraint("total_duration_seconds >= 0",
                           name="ck_class_attendance_duration_nonnegative"),
        sa.CheckConstraint("session_count >= 0",
                           name="ck_class_attendance_sessions_nonnegative"),
    )
    op.create_index("ix_class_attendance_class_user", "class_attendance",
                    ["class_id", "user_id"], unique=True)
    op.create_index("ix_class_attendance_class_classification", "class_attendance",
                    ["class_id", "classification"])

    op.create_table(
        "class_attendance_heartbeats",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("attendance_id", sa.String(36),
                  sa.ForeignKey("class_attendance.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("class_id", sa.String(36),
                  sa.ForeignKey("event_classes.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("left_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("provider_participant_ref", sa.String(128), nullable=True),
        *_ts_cols(),
    )
    op.create_index("ix_class_heartbeat_attendance", "class_attendance_heartbeats",
                    ["attendance_id", "joined_at"])
    op.create_index("ix_class_heartbeat_class_open", "class_attendance_heartbeats",
                    ["class_id", "left_at"])

    op.create_table(
        "class_attendance_consents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("class_id", sa.String(36),
                  sa.ForeignKey("event_classes.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("student_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("lecturer_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="pending", index=True),
        sa.Column("share_name", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("share_email", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("share_registration_number", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("institutional_reason", sa.Text(), nullable=True),
        sa.Column("consent_window_expires_at", sa.DateTime(timezone=True),
                  nullable=False),
        sa.Column("shared_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "status IN ('pending','shared','withdrawn','expired')",
            name="ck_class_consent_status"),
    )
    op.create_index("ix_class_consent_class_student", "class_attendance_consents",
                    ["class_id", "student_id"], unique=True)
    op.create_index("ix_class_consent_lecturer_status", "class_attendance_consents",
                    ["lecturer_id", "status"])
    op.create_index("ix_class_consent_window", "class_attendance_consents",
                    ["consent_window_expires_at"])

    op.create_table(
        "class_change_audit",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("class_id", sa.String(36),
                  sa.ForeignKey("event_classes.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("actor_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("change_type", sa.String(32), nullable=False, index=True),
        sa.Column("from_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("to_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        *_ts_cols(),
    )
    op.create_index("ix_class_audit_class_created", "class_change_audit",
                    ["class_id", "created_at"])

    op.create_table(
        "class_schedule_conflicts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("class_id", sa.String(36),
                  sa.ForeignKey("event_classes.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("related_id", sa.String(36), nullable=True),
        sa.Column("conflict_type", sa.String(32), nullable=False, index=True),
        sa.Column("severity", sa.String(16), nullable=False, index=True),
        sa.Column("affected_user_id", sa.String(36), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "conflict_type IN ('lecturer_double_booking','student_class_clash',"
            "'assessment_clash','exam_period_clash')",
            name="ck_class_conflict_type"),
        sa.CheckConstraint(
            "severity IN ('hard_block','warn','info')",
            name="ck_class_conflict_severity"),
    )
    op.create_index("ix_class_conflict_class", "class_schedule_conflicts",
                    ["class_id"])
    op.create_index("ix_class_conflict_user", "class_schedule_conflicts",
                    ["affected_user_id", "conflict_type"])

    # ========================================================================
    # C. Governance + participant communication
    # ========================================================================
    op.create_table(
        "event_national_region_approvals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_id", sa.String(36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("region_id", sa.String(36),
                  sa.ForeignKey("regions.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("decision", sa.String(16), nullable=False,
                  server_default="pending", index=True),
        sa.Column("reviewer_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "decision IN ('approved','rejected','pending')",
            name="ck_region_approval_decision"),
    )
    op.create_index("ix_region_approval_event_region",
                    "event_national_region_approvals",
                    ["event_id", "region_id"], unique=True)
    op.create_index("ix_region_approval_region_decision",
                    "event_national_region_approvals",
                    ["region_id", "decision"])

    op.create_table(
        "event_eligibility_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_id", sa.String(36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("rule_type", sa.String(24), nullable=False, index=True),
        sa.Column("rule_value", sa.String(120), nullable=True),
        sa.Column("rule_ref_id", sa.String(36), nullable=True),
        sa.Column("is_required", sa.Boolean(), nullable=False,
                  server_default=sa.true(), index=True),
        sa.Column("description", sa.Text(), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "rule_type IN ('institution','county','course','unit','group',"
            "'academic_year','semester','user_type')",
            name="ck_eligibility_rule_type"),
    )
    op.create_index("ix_eligibility_rule_event", "event_eligibility_rules",
                    ["event_id"])
    op.create_index("ix_eligibility_rule_type_ref", "event_eligibility_rules",
                    ["rule_type", "rule_ref_id"])

    op.create_table(
        "event_reminders",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_id", sa.String(36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=True, index=True),
        sa.Column("user_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("reminder_type", sa.String(16), nullable=False, index=True),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False,
                  index=True),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="scheduled", index=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "reminder_type IN ('24h','1h','15m','custom')",
            name="ck_event_reminder_type"),
        sa.CheckConstraint(
            "status IN ('scheduled','sent','skipped','cancelled')",
            name="ck_event_reminder_status"),
    )
    op.create_index("ix_event_reminder_due", "event_reminders",
                    ["status", "scheduled_for"])
    op.create_index("ix_event_reminder_event_user", "event_reminders",
                    ["event_id", "user_id"])

    op.create_table(
        "event_notification_log",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_id", sa.String(36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=True, index=True),
        sa.Column("user_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="SET NULL"),
                  nullable=True, index=True),
        sa.Column("notification_kind", sa.String(40), nullable=False, index=True),
        sa.Column("channel", sa.String(24), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "notification_kind IN ('event_published','event_approved',"
            "'event_rejected','event_changed','event_cancelled',"
            "'capacity_reached','attendance_confirmed','attendance_summary',"
            "'recording_available','recording_expiring','recording_removed',"
            "'question_answered','poll_opened','poll_results','reminder',"
            "'class_scheduled','class_rescheduled','class_cancelled',"
            "'class_emergency_reschedule')",
            name="ck_event_notification_kind"),
    )
    op.create_index("ix_event_notification_event_kind", "event_notification_log",
                    ["event_id", "notification_kind"])
    op.create_index("ix_event_notification_user", "event_notification_log",
                    ["user_id", "created_at"])

    op.create_table(
        "event_participant_messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_id", sa.String(36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("sender_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("audience", sa.String(16), nullable=False,
                  server_default="attendees", index=True),
        sa.Column("recipient_count", sa.Integer(), nullable=False, server_default="0"),
        *_ts_cols(),
        sa.CheckConstraint(
            "audience IN ('all','attendees','scope','eligible')",
            name="ck_event_message_audience"),
    )
    op.create_index("ix_event_message_event_created", "event_participant_messages",
                    ["event_id", "created_at"])

    op.create_table(
        "event_participant_message_recipients",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("message_id", sa.String(36),
                  sa.ForeignKey("event_participant_messages.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("user_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
    )
    op.create_index("ix_event_message_recipient_message_user",
                    "event_participant_message_recipients",
                    ["message_id", "user_id"], unique=True)

    # ========================================================================
    # D. Provider integration + hosting + recording consent
    # ========================================================================
    op.create_table(
        "meeting_provider_credentials",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("institution_id", sa.String(36),
                  sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                  nullable=True, index=True),
        sa.Column("provider", sa.String(16), nullable=False, index=True),
        sa.Column("account_label", sa.String(120), nullable=True),
        sa.Column("credentials_json", postgresql.JSONB(astext_type=sa.Text()),
                  nullable=True),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="active", index=True),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "provider IN ('zoom','google_meet','jitsi')",
            name="ck_meeting_credential_provider"),
        sa.CheckConstraint(
            "status IN ('active','invalid','revoked')",
            name="ck_meeting_credential_status"),
    )
    op.create_index("ix_meeting_credential_owner_provider",
                    "meeting_provider_credentials",
                    ["owner_id", "provider", "status"])
    op.create_index("ix_meeting_credential_institution",
                    "meeting_provider_credentials",
                    ["institution_id", "provider"])

    op.create_table(
        "provider_meetings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("provider", sa.String(16), nullable=False, index=True),
        sa.Column("provider_meeting_id", sa.String(255), nullable=False, index=True),
        sa.Column("event_id", sa.String(36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=True, index=True),
        sa.Column("class_id", sa.String(36),
                  sa.ForeignKey("event_classes.id", ondelete="CASCADE"),
                  nullable=True, index=True),
        sa.Column("join_url", sa.String(1000), nullable=False),
        sa.Column("host_url", sa.String(1000), nullable=True),
        sa.Column("passcode", sa.String(64), nullable=True),
        sa.Column("scheduled_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scheduled_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="created", index=True),
        sa.Column("provider_payload", postgresql.JSONB(astext_type=sa.Text()),
                  nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "provider IN ('zoom','google_meet','jitsi')",
            name="ck_provider_meeting_provider"),
        sa.CheckConstraint(
            "status IN ('created','started','ended','failed')",
            name="ck_provider_meeting_status"),
    )
    op.create_index("ix_provider_meeting_provider_ref", "provider_meetings",
                    ["provider", "provider_meeting_id"], unique=True)
    op.create_index("ix_provider_meeting_event", "provider_meetings", ["event_id"])
    op.create_index("ix_provider_meeting_class", "provider_meetings", ["class_id"])

    op.create_table(
        "meeting_hosting_charges",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_type", sa.String(16), nullable=False, index=True),
        sa.Column("session_id", sa.String(36), nullable=False, index=True),
        sa.Column("charged_to_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="SET NULL"),
                  nullable=True, index=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("blocks", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("amount_kshs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="charged", index=True),
        sa.Column("refunded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("refund_reason", sa.Text(), nullable=True),
        sa.Column("transaction_id", sa.String(36),
                  sa.ForeignKey("transactions.id", ondelete="SET NULL"),
                  nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "status IN ('charged','refunded','waived')",
            name="ck_hosting_charge_status"),
        sa.CheckConstraint("amount_kshs >= 0", name="ck_hosting_charge_nonnegative"),
    )
    op.create_index("ix_hosting_charge_session", "meeting_hosting_charges",
                    ["session_type", "session_id"])
    op.create_index("ix_hosting_charge_status", "meeting_hosting_charges",
                    ["status", "created_at"])

    op.create_table(
        "recording_consent_grants",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_id", sa.String(36),
                  sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("user_id", sa.String(36),
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="granted", index=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=True,
                  index=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "status IN ('granted','declined','revoked','expired')",
            name="ck_recording_consent_status"),
    )
    op.create_index("ix_recording_consent_event_user", "recording_consent_grants",
                    ["event_id", "user_id"], unique=True)
    op.create_index("ix_recording_consent_status", "recording_consent_grants",
                    ["status", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_recording_consent_status", table_name="recording_consent_grants")
    op.drop_index("ix_recording_consent_event_user",
                  table_name="recording_consent_grants")
    op.drop_table("recording_consent_grants")

    op.drop_index("ix_hosting_charge_status", table_name="meeting_hosting_charges")
    op.drop_index("ix_hosting_charge_session", table_name="meeting_hosting_charges")
    op.drop_table("meeting_hosting_charges")

    op.drop_index("ix_provider_meeting_class", table_name="provider_meetings")
    op.drop_index("ix_provider_meeting_event", table_name="provider_meetings")
    op.drop_index("ix_provider_meeting_provider_ref", table_name="provider_meetings")
    op.drop_table("provider_meetings")

    op.drop_index("ix_meeting_credential_institution",
                  table_name="meeting_provider_credentials")
    op.drop_index("ix_meeting_credential_owner_provider",
                  table_name="meeting_provider_credentials")
    op.drop_table("meeting_provider_credentials")

    op.drop_index("ix_event_message_recipient_message_user",
                  table_name="event_participant_message_recipients")
    op.drop_table("event_participant_message_recipients")
    op.drop_index("ix_event_message_event_created",
                  table_name="event_participant_messages")
    op.drop_table("event_participant_messages")
    op.drop_index("ix_event_notification_user", table_name="event_notification_log")
    op.drop_index("ix_event_notification_event_kind",
                  table_name="event_notification_log")
    op.drop_table("event_notification_log")
    op.drop_index("ix_event_reminder_event_user", table_name="event_reminders")
    op.drop_index("ix_event_reminder_due", table_name="event_reminders")
    op.drop_table("event_reminders")
    op.drop_index("ix_eligibility_rule_type_ref", table_name="event_eligibility_rules")
    op.drop_index("ix_eligibility_rule_event", table_name="event_eligibility_rules")
    op.drop_table("event_eligibility_rules")
    op.drop_index("ix_region_approval_region_decision",
                  table_name="event_national_region_approvals")
    op.drop_index("ix_region_approval_event_region",
                  table_name="event_national_region_approvals")
    op.drop_table("event_national_region_approvals")

    op.drop_index("ix_class_conflict_user", table_name="class_schedule_conflicts")
    op.drop_index("ix_class_conflict_class", table_name="class_schedule_conflicts")
    op.drop_table("class_schedule_conflicts")
    op.drop_index("ix_class_audit_class_created", table_name="class_change_audit")
    op.drop_table("class_change_audit")
    op.drop_index("ix_class_consent_window", table_name="class_attendance_consents")
    op.drop_index("ix_class_consent_lecturer_status",
                  table_name="class_attendance_consents")
    op.drop_index("ix_class_consent_class_student",
                  table_name="class_attendance_consents")
    op.drop_table("class_attendance_consents")
    op.drop_index("ix_class_heartbeat_class_open",
                  table_name="class_attendance_heartbeats")
    op.drop_index("ix_class_heartbeat_attendance",
                  table_name="class_attendance_heartbeats")
    op.drop_table("class_attendance_heartbeats")
    op.drop_index("ix_class_attendance_class_classification",
                  table_name="class_attendance")
    op.drop_index("ix_class_attendance_class_user", table_name="class_attendance")
    op.drop_table("class_attendance")
    op.drop_index("ix_class_meeting", table_name="event_classes")
    op.drop_index("ix_class_status_start", table_name="event_classes")
    op.drop_index("ix_class_unit_start", table_name="event_classes")
    op.drop_index("ix_class_lecturer_start", table_name="event_classes")
    op.drop_table("event_classes")
    op.drop_index("ix_unit_instructor_unit", table_name="unit_instructor_assignments")
    op.drop_index("ix_unit_instructor_lecturer",
                  table_name="unit_instructor_assignments")
    op.drop_table("unit_instructor_assignments")

    # Undo the `events` conference extension.
    op.drop_constraint("ck_event_scope_type", "events", type_="check")
    op.create_check_constraint(
        "ck_event_scope_type", "events",
        "scope_type IN ('institution','county','national')",
    )
    op.drop_index("ix_events_conference", table_name="events")
    op.drop_index("ix_events_parent", table_name="events")
    for col in ("is_conference", "parent_event_id", "track_name", "series_id"):
        op.drop_column("events", col)
