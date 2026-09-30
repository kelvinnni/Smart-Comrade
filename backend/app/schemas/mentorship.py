"""Module 008 — Mentorship : request schemas."""
from datetime import datetime

from pydantic import BaseModel, Field


class InternalProfileCreate(BaseModel):
    user_id: str
    display_name: str
    headline: str | None = None
    bio: str | None = None
    expertise_fields: list[str] = []
    domains: list[str] = []
    mentorship_types: list[str] = []
    theory: str = "competent"
    practical: str = "competent"
    max_mentees: int = 10


class ExternalProfileCreate(BaseModel):
    external_user_id: str
    display_name: str
    headline: str | None = None
    bio: str | None = None
    expertise_fields: list[str] = []
    domains: list[str] = []
    mentorship_types: list[str] = []
    limitations: str | None = None
    experience_summary: str | None = None
    availability: str | None = None
    institution_name: str | None = None
    theory: str = "competent"
    practical: str = "competent"


class ProfileApproval(BaseModel):
    approved: bool = True
    reason: str | None = None


class ProfileUpdate(BaseModel):
    display_name: str | None = None
    headline: str | None = None
    bio: str | None = None
    availability: str | None = None
    timezone: str | None = None
    domains: list[str] | None = None
    expertise_fields: list[str] | None = None
    mentorship_types: list[str] | None = None
    limitations: str | None = None
    experience_summary: str | None = None
    is_directory_listed: bool | None = None
    max_mentees: int | None = None


class CompetencySet(BaseModel):
    theory: str
    practical: str
    reason: str | None = None


class AvailabilitySlot(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6)
    start_time: str = "08:00"
    end_time: str = "17:00"
    slot_type: str = "open"


class AvailabilitySet(BaseModel):
    slots: list[AvailabilitySlot]


class CandidateInvite(BaseModel):
    candidate_id: str


class CandidateResponse(BaseModel):
    accept: bool
    reason: str | None = None


class StageSignOff(BaseModel):
    stage: str
    evidence: dict | None = None
    defer_reason: str | None = None


class TrainingComplete(BaseModel):
    module_key: str
    assessment_score: float | None = None


class SupervisedExperience(BaseModel):
    phase: str
    supervising_mentor_id: str
    sessions_observed: int = 1
    notes: str | None = None


class PanelReviewSubmit(BaseModel):
    panel_members: list[dict]
    decision: str = "recommended"
    notes: str | None = None
    recommended_archetype: str | None = None


class ConductSign(BaseModel):
    version: str = "1.0"
    signature_ref: str | None = None


class GrantCertification(BaseModel):
    theory: str | None = None
    practical: str | None = None


class RenewCertification(BaseModel):
    activity_evidence: dict | None = None
    training_updated: bool = False


class SuspendCertification(BaseModel):
    reason: str
    freeze_mentorships: bool = True


class RevokeCertification(BaseModel):
    reason: str
    close_mentorships: bool = True


class MatchRequestCreate(BaseModel):
    need_profile: str | None = None
    mentorship_type: str | None = None
    archetype_preference: str | None = None
    expertise_needed: list[str] = []
    group_id: str | None = None
    directed_by: str | None = None
    directed_reason: str | None = None


class MatchDecision(BaseModel):
    mentor_profile_id: str


class MentorshipRequest(BaseModel):
    mentor_profile_id: str
    scope: str = Field(..., min_length=5)
    mentorship_type: str = "academic"
    message: str | None = None
    expected_duration: str | None = None


class RequestDecision(BaseModel):
    accept: bool
    reason: str | None = None


class ScopeChange(BaseModel):
    scope: str = Field(..., min_length=5)


class GroupMentorshipRequest(BaseModel):
    group_id: str
    mentor_profile_id: str
    mode: str
    need_profile: dict = {}
    proposed_start: datetime
    proposed_end: datetime | None = None
    short_term_goals: list[dict] = []


class ConsentDecision(BaseModel):
    granted: bool = True


class ExtensionRequest(BaseModel):
    new_end: datetime


class ReasonRequest(BaseModel):
    reason: str | None = None


class SessionPropose(BaseModel):
    relationship_id: str | None = None
    group_engagement_id: str | None = None
    scheduled_at: datetime
    duration_minutes: int | None = None
    mode: str = "virtual"
    location: str | None = None
    virtual_link: str | None = None
    title: str | None = None


class SessionReschedule(BaseModel):
    scheduled_at: datetime
    reason: str | None = None


class SessionConduct(BaseModel):
    notes: str | None = None
    follow_up_items: list[dict] = []


class GoalPropose(BaseModel):
    title: str
    description: str | None = None
    target_date: datetime | None = None
    relationship_id: str | None = None
    group_engagement_id: str | None = None
    milestones: list[dict] = []


class GoalProgress(BaseModel):
    progress_percent: int = Field(..., ge=0, le=100)


class MilestoneComplete(BaseModel):
    evidence: str | None = None


class FeedbackSubmit(BaseModel):
    direction: str
    relationship_id: str | None = None
    group_engagement_id: str | None = None
    session_id: str | None = None
    about_user_id: str | None = None
    is_anonymous: bool = False
    helpfulness: int | None = Field(None, ge=1, le=5)
    relevance: int | None = Field(None, ge=1, le=5)
    professionalism: int | None = Field(None, ge=1, le=5)
    responsiveness: int | None = Field(None, ge=1, le=5)
    consistency: int | None = Field(None, ge=1, le=5)
    comment: str | None = None


class EvaluationRecord(BaseModel):
    area_scores: dict
    feedback_summary: str | None = None
    outcome: str | None = None
    evaluator_notes: list[dict] = []


class EvaluationResponse(BaseModel):
    response: str


class AppealCreate(BaseModel):
    reason: str
    panel: list[str] = []


class AppealDecide(BaseModel):
    outcome: str
    notes: str | None = None


class MisconductReport(BaseModel):
    relationship_id: str
    summary: str
    content_excerpt: str | None = None


class InvestigationOpen(BaseModel):
    reported_against_user_id: str
    summary: str
    mentor_profile_id: str | None = None
    relationship_id: str | None = None
    justification: str | None = None


class InvestigationAccess(BaseModel):
    justification: str = Field(..., min_length=20)


class InvestigationResolve(BaseModel):
    outcome: str
    notes: str | None = None
    mentor_action: str | None = None
