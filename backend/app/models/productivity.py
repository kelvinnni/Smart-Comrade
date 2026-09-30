"""
Module 010 — Student Productivity.

Personal coordination + recovery hub. Reads live from other modules,
writes only to itself. The only outward effects are notification events
and daily AI-pass payments. All student data here is private.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON, Boolean, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Vocabulary ──────────────────────────────────────────────────────────────
TIME_BLOCK_TYPES = ("study", "business", "unavailable", "commitment", "personal")
TASK_STATUSES = ("todo", "in_progress", "completed", "postponed", "cancelled")
TASK_PRIORITIES = ("low", "medium", "high", "urgent")
GOAL_STATUSES = ("active", "achieved", "overdue", "cancelled")
REMINDER_STATUSES = ("pending", "snoozed", "dismissed", "sent")
CATCHUP_STATUSES = (
    "recorded", "discovering", "resources_found", "summarised",
    "task_created", "completed", "abandoned",
)
AI_PASS_TIERS = ("student_daily", "mentor_daily", "mentor_monthly")

# Tier economics (Module 008 §19.7 / Module 010).
AI_PASS_CATALOGUE: dict[str, dict] = {
    "student_daily": {"amount": 20, "requests": 25, "period": "day", "currency": "KES"},
    "mentor_daily": {"amount": 100, "requests": 50, "period": "day", "currency": "KES"},
    "mentor_monthly": {"amount": 1400, "requests": 50, "period": "month", "currency": "KES"},
}


class TimeBlock(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "productivity_time_blocks"
    __table_args__ = (
        Index("ix_time_blocks_user", "user_id"),
        Index("ix_time_blocks_start", "start_at"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    block_type: Mapped[str] = mapped_column(String(32), nullable=False, default="study")
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recurrence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_flexible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class StudyPlan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "study_plans"
    __table_args__ = (Index("ix_study_plans_user", "user_id"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    unit_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("units.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    objectives: Mapped[str | None] = mapped_column(Text, nullable=True)
    personal_objectives: Mapped[list | None] = mapped_column(JSON, nullable=True)
    target_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revision_starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revision_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    available_study_hours: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class StudyPlanTopic(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "study_plan_topics"
    __table_args__ = (Index("ix_study_plan_topics_plan", "study_plan_id"),)

    study_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("study_plans.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    activity: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    question_tag: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProductivityTask(Base, UUIDMixin, TimestampMixin):
    """Personal task. Linking is single and optional (unit|assessment|project)."""
    __tablename__ = "productivity_tasks"
    __table_args__ = (
        Index("ix_productivity_tasks_user", "user_id"),
        Index("ix_productivity_tasks_status", "status"),
        Index("ix_productivity_tasks_due", "due_date"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="todo")
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    linked_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    linked_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    source: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")
    source_ref_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    overdue_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProductivityGoal(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "productivity_goals"
    __table_args__ = (
        Index("ix_productivity_goals_user", "user_id"),
        Index("ix_productivity_goals_status", "status"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    linked_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    linked_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    overdue_prompted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProductivityGoalMilestone(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "productivity_goal_milestones"
    __table_args__ = (Index("ix_productivity_goal_milestones_goal", "goal_id"),)

    goal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("productivity_goals.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    target_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class StudySession(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "study_sessions"
    __table_args__ = (
        Index("ix_study_sessions_user", "user_id"),
        Index("ix_study_sessions_unit", "unit_id"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    unit_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("units.id"), nullable=True)
    topic: Mapped[str | None] = mapped_column(String(255), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    activities_completed: Mapped[list | None] = mapped_column(JSON, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    effectiveness_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    entry_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="timer")
    time_block_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class ProductivityReminder(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "productivity_reminders"
    __table_args__ = (
        Index("ix_productivity_reminders_user", "user_id"),
        Index("ix_productivity_reminders_remind", "remind_at"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    linked_type: Mapped[str] = mapped_column(String(32), nullable=False)
    linked_id: Mapped[str] = mapped_column(String(36), nullable=False)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    remind_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    snoozed_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    snooze_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MissedClassCatchUp(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "missed_class_catchups"
    __table_args__ = (
        Index("ix_missed_class_catchups_user", "user_id"),
        Index("ix_missed_class_catchups_class", "event_class_id"),
        Index("ix_missed_class_catchups_status", "status"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    unit_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("units.id"), nullable=True)
    event_class_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("event_classes.id"), nullable=True)
    class_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    class_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    topic_overview: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="recorded")
    resources: Mapped[list | None] = mapped_column(JSON, nullable=True)
    discovery_mode: Mapped[str | None] = mapped_column(String(16), nullable=True)  # plain | ai
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_summary_label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    catch_up_task_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("productivity_tasks.id"), nullable=True)
    academic_week_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AIDailyPass(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "ai_daily_passes"
    __table_args__ = (
        Index("ix_ai_daily_passes_user", "user_id"),
        Index("ix_ai_daily_passes_expiry", "expires_at"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    tier: Mapped[str] = mapped_column(String(32), nullable=False, default="student_daily")
    requests_allocated: Mapped[int] = mapped_column(Integer, nullable=False, default=25)
    requests_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    amount: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="KES")

    local_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    purchased_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    transaction_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class AIRequestLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "ai_request_logs"
    __table_args__ = (
        Index("ix_ai_request_logs_user", "user_id"),
        Index("ix_ai_request_logs_pass", "pass_id"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    pass_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("ai_daily_passes.id"), nullable=True)
    feature: Mapped[str] = mapped_column(String(64), nullable=False)
    source_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="consumed")
    refunded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
