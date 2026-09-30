"""
Pydantic schemas — governance, participant communication, conference.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Eligibility rules
# ============================================================================

class EligibilityRuleCreate(BaseModel):
    rule_type: str = Field(
        ...,
        description=(
            "institution | county | course | unit | group | academic_year "
            "| semester | user_type"
        ),
    )
    rule_ref_id: str | None = Field(None, min_length=36, max_length=36)
    rule_value: str | None = Field(None, max_length=120)
    is_required: bool = True
    description: str | None = Field(None, max_length=2000)


class EligibilityRuleRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    rule_type: str
    rule_ref_id: str | None
    rule_value: str | None
    is_required: bool
    description: str | None
    created_at: datetime


class EligibilityRuleListResponse(BaseModel):
    rules: list[EligibilityRuleRow]


class EligibilityEvaluateResponse(BaseModel):
    eligible: bool
    required_failures: list[str]
    optional_matched: bool
    rules_evaluated: int


class EligibilityAudienceResponse(BaseModel):
    event_id: str
    in_scope: int
    eligible: int
    excluded: int


# ============================================================================
# Participant-directed messages
# ============================================================================

class ParticipantMessageCreate(BaseModel):
    subject: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1, max_length=20000)
    audience: str = Field("attendees", description="all | attendees | scope | eligible")


class ParticipantMessageRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    sender_id: str
    subject: str
    body: str
    audience: str
    recipient_count: int
    created_at: datetime


class ParticipantMessageListResponse(BaseModel):
    messages: list[ParticipantMessageRow]


# ============================================================================
# Reminders
# ============================================================================

class ReminderRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str | None
    user_id: str
    reminder_type: str
    scheduled_for: datetime
    status: str
    sent_at: datetime | None
    detail: str | None


class ReminderListResponse(BaseModel):
    reminders: list[ReminderRow]


# ============================================================================
# Per-region national approval
# ============================================================================

class RegionApprovalDecision(BaseModel):
    approve: bool
    reason: str | None = Field(None, max_length=2000)


class RegionApprovalRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    region_id: str
    decision: str
    reviewer_id: str | None
    reviewed_at: datetime | None
    reason: str | None
    created_at: datetime


class RegionApprovalListResponse(BaseModel):
    event_id: str
    total_regions: int
    pending: int
    approved: int
    rejected: int
    visible_region_ids: list[str]
    approvals: list[RegionApprovalRow]


# ============================================================================
# Conference
# ============================================================================

class ConferenceSessionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str | None = Field(None, max_length=20000)
    starts_at: datetime
    ends_at: datetime | None = None
    track_name: str | None = Field(None, max_length=120)
    location: str | None = Field(None, max_length=255)
    virtual_link: str | None = Field(None, max_length=500)
    event_type: str | None = Field(None, max_length=32)
    max_participants: int | None = Field(None, ge=1, le=100000)
    meeting_provider: str | None = Field(None, max_length=16)
    meeting_id: str | None = Field(None, max_length=128)


# ============================================================================
# Hosting / meetings
# ============================================================================

class HostingQuoteResponse(BaseModel):
    provider: str
    is_byo: bool
    duration_minutes: int
    blocks: int
    amount_kshs: int
