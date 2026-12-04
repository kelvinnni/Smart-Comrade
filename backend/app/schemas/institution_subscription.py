"""Schemas for institution-wide subscription grants and entitlements."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InstitutionSubscriptionGrant(BaseModel):
    plan_type: Literal["monthly", "yearly", "custom"] = "yearly"

    period_start: date | None = Field(
        None, description="Defaults to today when omitted.",
    )
    period_end: date | None = Field(
        None,
        description=(
            "Defaults to one year (yearly/custom) or one month (monthly) "
            "from the start date."
        ),
    )

    seats: int | None = Field(
        None,
        ge=0,
        description=(
            "NULL covers every student in the institution. A number caps the "
            "entitlement at that many active enrollments."
        ),
    )

    reference: str | None = Field(None, max_length=64)
    notes: str | None = Field(None, max_length=2000)


class InstitutionSubscriptionRevoke(BaseModel):
    reason: str = Field(..., min_length=5, max_length=2000)


class InstitutionSubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    institution_id: str
    plan_type: str
    status: str
    seats: int | None
    period_start: datetime
    period_end: datetime
    granted_by: str | None
    granted_at: datetime
    revoked_by: str | None
    revoked_at: datetime | None
    revoke_reason: str | None
    reference: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class InstitutionEntitlementResponse(BaseModel):
    """What a caller is actually entitled to right now."""

    has_entitlement: bool
    institution_id: str | None = None
    institution_name: str | None = None
    status: str = "none"
    source: str | None = None
    period_end: datetime | None = None
    seats: int | None = None
    active_student_count: int | None = None
    reason: str | None = None
