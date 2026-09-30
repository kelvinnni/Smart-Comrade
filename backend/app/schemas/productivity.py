"""Module 010 — Student Productivity : request schemas."""
from datetime import datetime

from pydantic import BaseModel, Field


class TimeBlockCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    start_at: datetime
    end_at: datetime
    block_type: str = "study"
    notes: str | None = None
    is_flexible: bool = False
    recurrence: dict | None = None


class TimeBlockUpdate(BaseModel):
    title: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    block_type: str | None = None
    notes: str | None = None
    is_flexible: bool | None = None
    recurrence: dict | None = None


class StudyPlanCreate(BaseModel):
    title: str
    unit_id: str | None = None
    objectives: str | None = None
    personal_objectives: list[str] = []
    target_date: datetime | None = None
    revision_starts_at: datetime | None = None
    revision_ends_at: datetime | None = None
    available_study_hours: float | None = None
    topics: list[dict] = []


class StudyPlanTopicCreate(BaseModel):
    title: str
    activity: str | None = None
    target_date: datetime | None = None
    question_tag: str | None = None


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    category: str | None = None
    priority: str = "medium"
    due_date: datetime | None = None
    linked_type: str | None = None
    linked_id: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    priority: str | None = None
    due_date: datetime | None = None
    status: str | None = None


class GoalCreate(BaseModel):
    title: str
    description: str | None = None
    category: str | None = None
    target_date: datetime | None = None
    linked_type: str | None = None
    linked_id: str | None = None
    milestones: list[dict] = []


class GoalUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    target_date: datetime | None = None
    status: str | None = None


class SessionStart(BaseModel):
    unit_id: str | None = None
    topic: str | None = None
    time_block_id: str | None = None


class SessionEnd(BaseModel):
    activities_completed: list[dict] = []
    notes: str | None = None
    effectiveness_rating: int | None = Field(None, ge=1, le=5)


class RetrospectiveSession(BaseModel):
    started_at: datetime
    ended_at: datetime
    unit_id: str | None = None
    topic: str | None = None
    activities_completed: list[dict] = []
    notes: str | None = None
    effectiveness_rating: int | None = Field(None, ge=1, le=5)


class ReminderCreate(BaseModel):
    linked_type: str
    linked_id: str
    remind_at: datetime
    message: str | None = None


class ReminderSnooze(BaseModel):
    option: str = Field(..., description="15m|1h|next_day")


class MissedClassCreate(BaseModel):
    topic_overview: str = Field(..., min_length=5)
    event_class_id: str | None = None
    unit_id: str | None = None
    class_title: str | None = None
    class_date: datetime | None = None


class CatchUpTaskCreate(BaseModel):
    due_date: datetime | None = None


class AIPassPurchase(BaseModel):
    tier: str = "student_daily"
    transaction_id: str | None = None
    auto_renew: bool = False
