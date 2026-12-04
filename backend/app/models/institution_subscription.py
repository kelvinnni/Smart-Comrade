"""Institution-wide subscription entitlement.

A Super Administrator can grant an institution a subscription that covers every
student enrolled there. Students inside a covered institution are not gated by
per-student or per-group subscription checks.

One active grant per institution at a time; previous grants are revoked when a
new one supersedes them, preserving the full administrative history.
"""
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


INSTITUTION_SUB_ACTIVE = "active"
INSTITUTION_SUB_EXPIRING = "expiring"
INSTITUTION_SUB_GRACE = "grace"
INSTITUTION_SUB_EXPIRED = "expired"
INSTITUTION_SUB_REVOKED = "revoked"

INSTITUTION_SUB_STATUSES = (
    INSTITUTION_SUB_ACTIVE,
    INSTITUTION_SUB_EXPIRING,
    INSTITUTION_SUB_GRACE,
    INSTITUTION_SUB_EXPIRED,
    INSTITUTION_SUB_REVOKED,
)

INSTITUTION_SUB_PLANS = ("monthly", "yearly", "custom")

# Days an institution keeps access after the paid period ends.
INSTITUTION_SUB_GRACE_DAYS = 14
# Access is considered "expiring" inside this window.
INSTITUTION_SUB_EXPIRING_DAYS = 30


class InstitutionSubscription(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "institution_subscriptions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active','expiring','grace','expired','revoked')",
            name="ck_inst_sub_status",
        ),
        CheckConstraint(
            "plan_type IN ('monthly','yearly','custom')",
            name="ck_inst_sub_plan",
        ),
        CheckConstraint("seats IS NULL OR seats >= 0", name="ck_inst_sub_seats"),
        Index("ix_inst_sub_institution", "institution_id"),
        Index("ix_inst_sub_status", "status"),
        Index("ix_inst_sub_period_end", "period_end"),
    )

    institution_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    plan_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default="yearly",
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=INSTITUTION_SUB_ACTIVE, index=True,
    )

    # NULL seats means the whole institution is covered for any number of
    # students. A number caps the entitlement to that many enrolled students.
    seats: Mapped[int | None] = mapped_column(Integer, nullable=True)

    period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )

    granted_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    revoked_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    revoke_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    reference: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<InstitutionSubscription institution={self.institution_id} "
            f"status={self.status} ends={self.period_end}>"
        )
