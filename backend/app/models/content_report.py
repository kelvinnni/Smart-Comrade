"""General content reports raised from the student app (module 14 / 22).

This is deliberately separate from ``CommunityMessageReport`` (forum/community
messages only) and ``PlatformReport`` (generated analytics exports). It records
a student flagging any surfaced item — an announcement, event, project, group,
opportunity or resource — for moderator review.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin

VALID_REPORT_STATUSES = ("pending", "reviewing", "resolved", "dismissed")
VALID_REPORT_REASONS = (
    "misleading_information",
    "spam",
    "harassment",
    "hate_speech",
    "academic_integrity",
    "inappropriate_content",
    "other",
)


class ContentReport(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "content_reports"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_REPORT_STATUSES)})",
            name="ck_content_report_status",
        ),
        Index("ix_content_reports_reporter", "reporter_id"),
        Index("ix_content_reports_status", "status"),
        Index("ix_content_reports_target", "content_type", "content_id"),
    )

    reporter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False,
    )
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    content_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reason: Mapped[str] = mapped_column(String(48), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending",
    )

    reviewed_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            f"<ContentReport {self.id} {self.content_type}:{self.content_id} "
            f"{self.status}>"
        )
