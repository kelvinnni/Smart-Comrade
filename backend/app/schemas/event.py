"""
Pydantic schemas for the Events module.

Event is a listing. Optional capacity. Attendance, Q&A, polls and
recordings are supplied on top of the listing.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Event — create / update
# ============================================================================

class EventCreate(BaseModel):
    listing_type: str = Field(..., description="free | paid")
    event_type: str = Field(
        ...,
        description=(
            "seminar | forum | group_interchange | trip | business | other"
        ),
    )
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=1, max_length=50000)

    starts_at: datetime
    ends_at: datetime | None = None

    location: str | None = Field(None, max_length=255)
    virtual_link: str | None = Field(None, max_length=500)

    source_type: str | None = Field(
        None, max_length=32, description="forum | project | external_url",
    )
    source_id: str | None = Field(None, max_length=36)

    scope_type: str = Field(
        "institution",
        description="institution | county | national",
    )
    scope_ref_id: str | None = Field(None, min_length=36, max_length=36)

    max_participants: int | None = Field(None, ge=1, le=100000)
    meeting_provider: str | None = Field(
        None, description="zoom | google_meet | jitsi | manual",
    )
    meeting_id: str | None = Field(None, max_length=128)


class EventUpdate(BaseModel):
    title: str | None = Field(None, min_length=3, max_length=255)
    description: str | None = Field(None, min_length=1, max_length=50000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location: str | None = Field(None, max_length=255)
    virtual_link: str | None = Field(None, max_length=500)
    max_participants: int | None = Field(None, ge=1, le=100000)
    meeting_provider: str | None = None
    meeting_id: str | None = Field(None, max_length=128)


class EventCancelRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)


# ============================================================================
# Event — responses
# ============================================================================

class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    publisher_id: str
    listing_type: str
    event_type: str
    title: str
    description: str
    starts_at: datetime
    ends_at: datetime | None
    location: str | None
    virtual_link: str | None
    source_type: str | None
    source_id: str | None
    scope_type: str
    scope_ref_id: str | None
    status: str
    published_at: datetime | None
    expires_at: datetime | None
    hidden_until: datetime | None
    cancellation_reason: str | None
    max_participants: int | None
    meeting_provider: str | None
    meeting_id: str | None
    created_at: datetime
    updated_at: datetime


class EventListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    publisher_id: str
    listing_type: str
    event_type: str
    title: str
    starts_at: datetime
    scope_type: str
    scope_ref_id: str | None
    status: str
    published_at: datetime | None
    expires_at: datetime | None
    max_participants: int | None


class EventListResponse(BaseModel):
    events: list[EventListItem]
    next_cursor: str | None
    has_more: bool


# ============================================================================
# Approvals
# ============================================================================

class EventApprovalDecision(BaseModel):
    approve: bool
    reason: str | None = Field(None, max_length=2000)


class EventApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    submitter_id: str
    submitted_at: datetime
    reviewer_id: str | None
    reviewed_at: datetime | None
    decision: str | None
    decision_reason: str | None
    resubmission_count: int
    created_at: datetime
    updated_at: datetime


class EventApprovalHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    approval_id: str | None
    actor_id: str | None
    from_status: str | None
    to_status: str
    reason: str | None
    created_at: datetime


class EventApprovalHistoryListResponse(BaseModel):
    history: list[EventApprovalHistoryItem]
    next_cursor: str | None
    has_more: bool


class EventPendingApprovalItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    approval_id: str
    event_id: str
    submitter_id: str
    submitted_at: datetime
    resubmission_count: int
    event_title: str
    event_type: str
    listing_type: str
    scope_type: str
    scope_ref_id: str | None
    starts_at: datetime


class EventPendingApprovalListResponse(BaseModel):
    approvals: list[EventPendingApprovalItem]
    next_cursor: str | None
    has_more: bool


# ============================================================================
# Join
# ============================================================================

class EventJoinResponse(BaseModel):
    join_url: str
    provider: str | None
    capacity: int | None
    current_attendees: int


# ============================================================================
# Attendance
# ============================================================================

class AttendanceRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    total_duration_seconds: int
    session_count: int
    first_joined_at: datetime | None
    last_left_at: datetime | None
    classification: str


class AttendanceListResponse(BaseModel):
    attendance: list[AttendanceRow]
    total: int


class MyAttendanceResponse(BaseModel):
    attended: bool
    total_duration_seconds: int | None = None
    session_count: int | None = None
    classification: str | None = None
    first_joined_at: datetime | None = None
    last_left_at: datetime | None = None


# ============================================================================
# Q&A
# ============================================================================

class QuestionCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)


class QuestionAnswer(BaseModel):
    body: str = Field(..., min_length=1, max_length=5000)


class QuestionRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    author_id: str
    body: str
    upvote_count: int
    is_answered: bool
    answer_body: str | None
    answered_at: datetime | None
    created_at: datetime


class QuestionListResponse(BaseModel):
    questions: list[QuestionRow]


# ============================================================================
# Polls
# ============================================================================

class PollCreate(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    options: list[str] = Field(..., min_length=2, max_length=20)
    is_anonymous: bool = False


class PollVoteRequest(BaseModel):
    option_id: str = Field(..., min_length=36, max_length=36)


class PollOptionResult(BaseModel):
    option_id: str
    label: str
    votes: int
    percentage: float


class PollResultResponse(BaseModel):
    poll_id: str
    question: str
    status: str
    is_anonymous: bool
    total_votes: int
    options: list[PollOptionResult]


class PollSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    question: str
    status: str
    is_anonymous: bool
    created_at: datetime


class PollListResponse(BaseModel):
    polls: list[PollSummary]


# ============================================================================
# Recordings
# ============================================================================

class RecordingRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    recording_type: str
    url: str
    duration_seconds: int | None
    publication: str
    published_at: datetime | None


class RecordingListResponse(BaseModel):
    recordings: list[RecordingRow]


class RecordingPublicationUpdate(BaseModel):
    publication: str = Field(
        ..., description="private | participants | public",
    )