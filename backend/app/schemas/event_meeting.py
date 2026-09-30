"""
Pydantic schemas — meeting provider integration + recording consent.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MeetingCreateRequest(BaseModel):
    provider: str = Field(..., description="zoom | google_meet | jitsi")
    topic: str = Field(..., min_length=1, max_length=255)
    starts_at: datetime
    duration_minutes: int = Field(..., ge=1, le=1440)

    # Bind the meeting to exactly one of an event or a class.
    event_id: str | None = Field(None, min_length=36, max_length=36)
    class_id: str | None = Field(None, min_length=36, max_length=36)

    # When the provider cannot be reached, generate a local Jitsi-style
    # room so the organiser still receives a link.
    allow_local_fallback: bool = False
    # Charge the Jitsi hosting fee at creation (per-session pricing).
    charge_hosting: bool = True


class ProviderMeetingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    provider_meeting_id: str
    event_id: str | None
    class_id: str | None
    join_url: str
    host_url: str | None
    passcode: str | None
    scheduled_start: datetime | None
    scheduled_end: datetime | None
    status: str
    created_at: datetime


class MeetingCreateResponse(BaseModel):
    meeting: ProviderMeetingResponse
    join_url: str
    provider: str
    hosting_charge_kshs: int
    local_fallback: bool = False


class RecordingConsentRequest(BaseModel):
    retention_days: int = Field(90, ge=1, le=3650)


class RecordingConsentRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    user_id: str
    status: str
    granted_at: datetime | None
    revoked_at: datetime | None
    retention_expires_at: datetime | None


class RecordingGovernanceResponse(BaseModel):
    event_id: str
    attendee_count: int
    granted: int
    declined: int
    undetermined: int
    publication_permitted: bool
    non_consenting_user_ids: list[str]


class HostingChargeRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_type: str
    session_id: str
    charged_to_id: str | None
    duration_minutes: int
    blocks: int
    amount_kshs: int
    status: str
    refunded_at: datetime | None
    refund_reason: str | None
    created_at: datetime


class HostingChargeListResponse(BaseModel):
    charges: list[HostingChargeRow]
