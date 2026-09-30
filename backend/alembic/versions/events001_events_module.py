"""Events module — listing and approval workflow.

Revision ID: events001
Revises: comms001
Create Date: 2026-09-24

Creates 3 tables:
  1. events
  2. event_approvals
  3. event_approval_history

Predecessor state:
  The Phase-12 financial migration (comms001) created a bare 'events'
  stub table (8 columns, 0 rows) so that event_advertisements could
  hold an FK. That stub has no model class, no service, no API. This
  migration retires it and installs the real events schema, then
  restores the FK on event_advertisements.
"""
from alembic import op
import sqlalchemy as sa


revision = "events001"
down_revision = "comms001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ========================================================================
    # 0. Retire the Phase-12 stub
    # ------------------------------------------------------------------------
    # The stub 'events' table (id, title, description, scope, status,
    # created_by, created_at, updated_at) has 0 rows and is referenced
    # only by event_advertisements via event_advertisements_event_id_fkey.
    # DROP ... CASCADE removes the stub AND that FK. The FK is restored
    # at the end of this upgrade against the new events table.
    # ========================================================================
    op.execute("DROP TABLE IF EXISTS events CASCADE")

    # ========================================================================
    # 1. events
    # ========================================================================
    op.create_table(
        "events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "publisher_id", sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column("listing_type", sa.String(length=16), nullable=False, index=True),
        sa.Column("event_type", sa.String(length=32), nullable=False, index=True),
        sa.Column("title", sa.String(length=255), nullable=False, index=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("virtual_link", sa.String(length=500), nullable=True),
        sa.Column("source_type", sa.String(length=32), nullable=True),
        sa.Column("source_id", sa.String(length=36), nullable=True),
        sa.Column("scope_type", sa.String(length=16), nullable=False,
                  server_default="institution", index=True),
        sa.Column("scope_ref_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("status", sa.String(length=24), nullable=False,
                  server_default="pending_approval", index=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True,
                  index=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True,
                  index=True),
        sa.Column("hidden_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.CheckConstraint(
            "listing_type IN ('free','paid')",
            name="ck_event_listing_type",
        ),
        sa.CheckConstraint(
            "event_type IN ('seminar','forum','group_interchange',"
            "'trip','business','other')",
            name="ck_event_type",
        ),
        sa.CheckConstraint(
            "scope_type IN ('institution','county','national')",
            name="ck_event_scope_type",
        ),
        sa.CheckConstraint(
            "status IN ('pending_approval','approved','rejected','published',"
            "'hidden','expired','cancelled','archived')",
            name="ck_event_status",
        ),
        sa.CheckConstraint(
            "listing_type != 'free' OR scope_type = 'institution'",
            name="ck_event_free_institution_only",
        ),
        sa.CheckConstraint(
            "(scope_type = 'national' AND scope_ref_id IS NULL) OR "
            "(scope_type != 'national' AND scope_ref_id IS NOT NULL)",
            name="ck_event_scope_consistency",
        ),
        sa.CheckConstraint(
            "(source_type IS NULL AND source_id IS NULL) OR "
            "(source_type IS NOT NULL AND source_id IS NOT NULL)",
            name="ck_event_source_consistency",
        ),
    )
    op.create_index("ix_events_scope", "events", ["scope_type", "scope_ref_id"])
    op.create_index(
        "ix_events_status_published", "events", ["status", "published_at"],
    )
    op.create_index(
        "ix_events_publisher", "events", ["publisher_id", "created_at"],
    )
    op.create_index("ix_events_source", "events", ["source_type", "source_id"])

    # ========================================================================
    # 2. event_approvals
    # ========================================================================
    op.create_table(
        "event_approvals",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "event_id", sa.String(length=36),
            sa.ForeignKey("events.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column(
            "submitter_id", sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False,
                  index=True),
        sa.Column(
            "reviewer_id", sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision", sa.String(length=16), nullable=True, index=True),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("resubmission_count", sa.Integer(), nullable=False,
                  server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.CheckConstraint(
            "decision IS NULL OR decision IN ('approved','rejected','withdrawn')",
            name="ck_event_approval_decision",
        ),
    )
    op.create_index(
        "ix_event_approvals_event", "event_approvals", ["event_id", "submitted_at"],
    )
    op.create_index(
        "ix_event_approvals_reviewer", "event_approvals", ["reviewer_id"],
    )
    op.create_index(
        "ix_event_approvals_pending", "event_approvals", ["decision"],
    )

    # ========================================================================
    # 3. event_approval_history
    # ========================================================================
    op.create_table(
        "event_approval_history",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "event_id", sa.String(length=36),
            sa.ForeignKey("events.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column(
            "approval_id", sa.String(length=36),
            sa.ForeignKey("event_approvals.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "actor_id", sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("from_status", sa.String(length=24), nullable=True),
        sa.Column("to_status", sa.String(length=24), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index(
        "ix_event_history_event_created",
        "event_approval_history", ["event_id", "created_at"],
    )
    op.create_index(
        "ix_event_history_to_status", "event_approval_history", ["to_status"],
    )

    # ========================================================================
    # 4. Restore the FK on event_advertisements that CASCADE removed
    # ------------------------------------------------------------------------
    # The Phase-12 stub FK was named 'event_advertisements_event_id_fkey'
    # and pointed at events.id with ON DELETE CASCADE. Recreate it under
    # the same name against the new events table so downstream schemas,
    # tools, and migrations that reference it by name stay consistent.
    # ========================================================================
    op.create_foreign_key(
        "event_advertisements_event_id_fkey",
        source_table="event_advertisements",
        referent_table="events",
        local_cols=["event_id"],
        remote_cols=["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    # ========================================================================
    # Reverse the upgrade in exact opposite order.
    # ========================================================================

    # 1. Remove the FK we restored on event_advertisements
    op.drop_constraint(
        "event_advertisements_event_id_fkey",
        "event_advertisements",
        type_="foreignkey",
    )

    # 2. Drop the three new tables in reverse dependency order
    op.drop_index("ix_event_history_to_status",
                  table_name="event_approval_history")
    op.drop_index("ix_event_history_event_created",
                  table_name="event_approval_history")
    op.drop_table("event_approval_history")

    op.drop_index("ix_event_approvals_pending", table_name="event_approvals")
    op.drop_index("ix_event_approvals_reviewer", table_name="event_approvals")
    op.drop_index("ix_event_approvals_event", table_name="event_approvals")
    op.drop_table("event_approvals")

    op.drop_index("ix_events_source", table_name="events")
    op.drop_index("ix_events_publisher", table_name="events")
    op.drop_index("ix_events_status_published", table_name="events")
    op.drop_index("ix_events_scope", table_name="events")
    op.drop_table("events")

    # 3. Recreate the Phase-12 stub so a downgrade lands cleanly back in
    #    the comms001 state.
    op.create_table(
        "events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("scope", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column(
            "created_by", sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )

    # 4. Restore the FK on event_advertisements pointing at the stub
    op.create_foreign_key(
        "event_advertisements_event_id_fkey",
        source_table="event_advertisements",
        referent_table="events",
        local_cols=["event_id"],
        remote_cols=["id"],
        ondelete="CASCADE",
    )