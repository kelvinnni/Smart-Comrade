"""
Pydantic schemas — the class face.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Create / reschedule / cancel
# ============================================================================

class ClassCreate(BaseModel):
    unit_id: str = Field(..., min_length=36, max_length=36)
    title: str = Field(..., min_length=3, max_length=255)
    description: str | None = Field(None, max_length=20000)

    starts_at: datetime
    ends_at: datetime

    semester_id: str | None = Field(None, min_length=36, max_length=36)
    location: str | None = Field(None, max_length=255)
    virtual_link: str | None = Field(None, max_length=500)

    meeting_provider: str | None = Field(
        None, description="zoom | google_meet | jitsi | manual",
    )
    meeting_id: str | None = Field(None, max_length=128)

    # Below the four-hour floor this reason is required and shown to
    # students in the notification.
    emergency_reason: str | None = Field(None, max_length=2000)
    # Force Seminar Mode even when the lecturer is the unit instructor.
    force_seminar: bool = False


class ClassRescheduleRequest(BaseModel):
    starts_at: datetime
    ends_at: datetime
    reason: str | None = Field(None, max_length=2000)
    emergency: bool = False


class ClassCancelRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)


# ============================================================================
# Responses
# ============================================================================

class ClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lecturer_id: str
    unit_id: str
    institution_id: str
    semester_id: str | None
    title: str
    description: str | None
    starts_at: datetime
    ends_at: datetime
    location: str | None
    virtual_link: str | None
    meeting_provider: str | None
    meeting_id: str | None
    status: str
    consent_mode: str
    is_emergency: bool
    emergency_reason: str | None
    reschedule_count: int
    cancellation_reason: str | None
    created_at: datetime
    updated_at: datetime


class ClassJoinResponse(BaseModel):
    class_id: str
    join_url: str | None
    provider: str | None
    disposition: str
    opens_at: datetime
    closes_at: datetime
    consent_mode: str
    # Unit Instructor Mode: the student is informed that attendance is
    # visible in full. Seminar Mode: count-only unless they opt in.
    attendance_visibility: str


class ClassAttendanceRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    total_duration_seconds: int
    session_count: int
    first_joined_at: datetime | None
    last_left_at: datetime | None
    classification: str


class ClassAttendanceListResponse(BaseModel):
    class_id: str
    attendance: list[ClassAttendanceRow]
    total: int


class LecturerAttendanceResponse(BaseModel):
    """The consent bridge as the lecturer sees it (free-form payload)."""
    mode: str
    count_only: bool
    total: int
    classification_counts: dict[str, int]
    participants: list[dict]
    identities_shared: int | None = None


# ============================================================================
# Consent bridge
# ============================================================================

class ConsentShareRequest(BaseModel):
    share_name: bool = True
    share_email: bool = False
    share_registration_number: bool = False
    institutional_reason: str | None = Field(None, max_length=2000)


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    class_id: str
    student_id: str
    lecturer_id: str
    status: str
    share_name: bool
    share_email: bool
    share_registration_number: bool
    institutional_reason: str | None
    consent_window_expires_at: datetime
    shared_at: datetime | None
    withdrawn_at: datetime | None


# ============================================================================
# Conflicts
# ============================================================================

class ConflictRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    class_id: str
    related_id: str | None
    conflict_type: str
    severity: str
    affected_user_id: str | None
    details: str | None
    created_at: datetime
