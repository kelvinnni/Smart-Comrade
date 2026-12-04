"""Institution-wide subscriptions.

Revision ID: instsub001
Revises: institution_study_levels
Create Date: 2026-11-22
"""
from alembic import op
import sqlalchemy as sa

revision = "instsub001"
down_revision = "institution_study_levels"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "institution_subscriptions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("institution_id", sa.String(length=36), nullable=False),
        sa.Column("plan_type", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("seats", sa.Integer(), nullable=True),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("granted_by", sa.String(length=36), nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_by", sa.String(length=36), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoke_reason", sa.Text(), nullable=True),
        sa.Column("reference", sa.String(length=64), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.text("now()"), nullable=False,
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True),
            server_default=sa.text("now()"), nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('active','expiring','grace','expired','revoked')",
            name="ck_inst_sub_status",
        ),
        sa.CheckConstraint(
            "plan_type IN ('monthly','yearly','custom')",
            name="ck_inst_sub_plan",
        ),
        sa.CheckConstraint(
            "seats IS NULL OR seats >= 0", name="ck_inst_sub_seats",
        ),
        sa.ForeignKeyConstraint(
            ["institution_id"], ["institutions.id"], ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["granted_by"], ["users.id"], ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["revoked_by"], ["users.id"], ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id"),
    )
    op.create_index(
        "ix_institution_subscriptions_institution_id",
        "institution_subscriptions", ["institution_id"],
    )
    op.create_index(
        "ix_institution_subscriptions_status",
        "institution_subscriptions", ["status"],
    )
    op.create_index(
        "ix_institution_subscriptions_period_end",
        "institution_subscriptions", ["period_end"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_institution_subscriptions_period_end",
        table_name="institution_subscriptions",
    )
    op.drop_index(
        "ix_institution_subscriptions_status",
        table_name="institution_subscriptions",
    )
    op.drop_index(
        "ix_institution_subscriptions_institution_id",
        table_name="institution_subscriptions",
    )
    op.drop_table("institution_subscriptions")
