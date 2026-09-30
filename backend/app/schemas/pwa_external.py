"""Module 013 — PWA & External Engagement : request schemas."""
from datetime import datetime

from pydantic import BaseModel, Field


class ExternalRegister(BaseModel):
    external_user_type: str
    email: str
    full_name: str
    user_id: str | None = None


class ProfileUpdate(BaseModel):
    full_name: str | None = None
    profile_image_url: str | None = None
    organization_name: str | None = None
    role_in_organization: str | None = None
    expertise_areas: list[str] | None = None
    bio: str | None = None
    phone: str | None = None
    website: str | None = None
    location: str | None = None
    profile_visibility: str | None = None


class VerificationDocument(BaseModel):
    doc_type: str
    file_url: str | None = None
    reference_value: str | None = None


class VerificationSubmit(BaseModel):
    documents: list[VerificationDocument]


class VerificationDecision(BaseModel):
    decision: str = Field(..., description="approve|reject|request_more_info")
    reason: str | None = None
    reviewer_role: str = "platform"


class ReverificationTrigger(BaseModel):
    reason: str


class ContributorRequestCreate(BaseModel):
    project_id: str
    pitch_card_id: str | None = None
    request_type: str = "contributor"
    expertise: list[str] = []
    background: str | None = None
    why_contribute: str | None = None
    proposed_add: str | None = None
    commitment_level: str | None = None


class SponsorRequestCreate(BaseModel):
    project_id: str
    pitch_card_id: str | None = None
    request_type: str = "sponsor"
    organization_name: str | None = None
    support_type: str = "financial"
    proposed_amount: float | None = None
    currency: str = "KES"
    terms: str | None = None
    duration: str | None = None


class RequestDecision(BaseModel):
    accept: bool
    reason: str | None = None


class RelationshipCreate(BaseModel):
    relationship_type: str
    scope: str | None = None
    terms: dict | None = None
    duration_days: int | None = None


class RelationshipRenew(BaseModel):
    duration_days: int
    terms: dict | None = None


class TerminationRequest(BaseModel):
    reason: str


class RelayMessageSend(BaseModel):
    content: str = Field(..., min_length=1)
    recipient_user_id: str | None = None
    subject: str | None = None
    attachments: list[dict] = []


class ConsentRecordRequest(BaseModel):
    consent_type: str
    object_type: str
    object_id: str
    scope: str | None = None


class ConsentWithdrawRequest(BaseModel):
    consent_type: str
    object_type: str
    object_id: str
    reason: str | None = None


class OpportunityCreate(BaseModel):
    opportunity_type: str
    title: str
    description: str | None = None
    organization_name: str | None = None
    location: str | None = None
    is_remote: bool = False
    eligibility: dict | None = None
    requirements: list[str] = []
    benefits: str | None = None
    application_url: str | None = None
    deadline: datetime | None = None
    duration: str | None = None
    terms: str | None = None
    institution_id: str | None = None


class OpportunityReview(BaseModel):
    approve: bool
    notes: str | None = None


class OpportunityClose(BaseModel):
    reason: str | None = None


class ModerationApply(BaseModel):
    external_user_id: str
    action_type: str
    reason: str
    trigger: str | None = None
    related_type: str | None = None
    related_id: str | None = None
    expires_at: datetime | None = None


class ModerationAppealCreate(BaseModel):
    reason: str


class ModerationAppealDecide(BaseModel):
    outcome: str
    notes: str | None = None


class AbuseResponse(BaseModel):
    action: str
    notes: str | None = None
    issue_moderation: bool = True
