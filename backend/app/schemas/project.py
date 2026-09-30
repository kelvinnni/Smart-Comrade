"""Module 006 — Projects & Innovation : request schemas."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str | None = None
    project_type: str = Field(..., description="academic|innovation|research|community")
    visibility: str = "private"
    unit_id: str | None = Field(None, min_length=36, max_length=36)
    semester_id: str | None = Field(None, min_length=36, max_length=36)
    group_id: str | None = None
    category: str | None = None
    tags: list[str] = []
    domain: str | None = None
    origin: str = "student_initiated"
    recruitment_modes: list[str] = []
    skill_needs: list[str] = []
    linked_problem_id: str | None = None
    assessment_id: str | None = None
    supervisor_id: str | None = None


class ProjectUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    visibility: str | None = None
    tags: list[str] | None = None
    category: str | None = None
    domain: str | None = None
    skill_needs: list[str] | None = None
    recruitment_modes: list[str] | None = None
    reason: str | None = None


class VisibilityChange(BaseModel):
    visibility: str
    reason: str | None = None


class ReasonRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)


class InviteMember(BaseModel):
    invitee_id: str
    proposed_role: str | None = None
    message: str | None = None


class InvitationResponse(BaseModel):
    accept: bool
    reason: str | None = None


class JoinRequestCreate(BaseModel):
    recruitment_mode: str
    motivation: str | None = None
    skills: list[str] = []
    requested_role: str | None = None


class JoinDecision(BaseModel):
    accept: bool
    reason: str | None = None


class RoleAssignment(BaseModel):
    user_id: str
    roles: list[str]
    replace: bool = True


class AddMember(BaseModel):
    user_id: str
    roles: list[str] = []


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    assignee_id: str | None = None
    due_date: datetime | None = None
    priority: str = "medium"


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    assignee_id: str | None = None
    due_date: datetime | None = None
    priority: str | None = None
    status: str | None = None


class MilestoneCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    responsible_member_ids: list[str] = []
    expected_deliverables: str | None = None
    deadline: datetime | None = None


class MilestoneComplete(BaseModel):
    evidence: dict | None = None


class MilestoneReview(BaseModel):
    accepted: bool
    notes: str | None = None


class DiscussionCreate(BaseModel):
    topic: str = Field(..., min_length=2, max_length=255)
    content: str = Field(..., min_length=1)
    parent_id: str | None = None


class AnnouncementCreate(BaseModel):
    title: str
    content: str
    priority: str = "normal"


class ProgressCreate(BaseModel):
    content: str = Field(..., min_length=2)
    evidence: list[dict] = []
    milestone_id: str | None = None


class FileCreate(BaseModel):
    original_name: str
    stored_path: str | None = None
    content_type: str | None = None
    size_bytes: int | None = None
    description: str | None = None
    parent_version_id: str | None = None


class DocumentationUpsert(BaseModel):
    doc_kind: str = Field(..., description="structured|technical|repository")
    section: str
    title: str | None = None
    content: str


class DocumentationReview(BaseModel):
    accepted: bool
    notes: str | None = None


class SubmissionCreate(BaseModel):
    files: list[dict] = []
    documentation_links: list[dict] = []
    notes: str | None = None


class SubmissionUpdate(BaseModel):
    files: list[dict] | None = None
    documentation_links: list[dict] | None = None
    notes: str | None = None


class MarkSubmission(BaseModel):
    reason: str | None = None


class ResubmitRequest(BaseModel):
    reason: str = Field(..., min_length=5)
    files: list[dict] | None = None
    documentation_links: list[dict] | None = None
    notes: str | None = None


class EvaluatorAssign(BaseModel):
    evaluator_id: str
    submission_id: str | None = None
    rubric: list[dict] | None = None


class EvaluationSubmit(BaseModel):
    criteria: list[dict]
    feedback: str | None = None
    decision: str | None = None


class EvaluationAppeal(BaseModel):
    reason: str = Field(..., min_length=10)
    panel: list[str] = []


class AppealDecision(BaseModel):
    outcome: str = Field(..., description="confirmed|corrected")
    corrected_score: float | None = None
    notes: str | None = None


class ContributionScore(BaseModel):
    member_id: str
    score: float
    max_score: float | None = None
    justification: str | None = None
    evidence: dict | None = None


class PeerRating(BaseModel):
    ratee_id: str
    rating: float = Field(..., ge=0, le=5)
    comment: str | None = None


class PortfolioItemCreate(BaseModel):
    project_id: str | None = None
    title: str
    summary: str | None = None
    item_type: str = "project"
    artifact_refs: list[dict] = []
    visibility: str = "private"


class PortfolioVisibility(BaseModel):
    visibility: str


class PortfolioShare(BaseModel):
    share_with: list[str]


# ── Innovation ──────────────────────────────────────────────────────────────

class ProblemCreate(BaseModel):
    title: str
    description: str | None = None
    domain: str | None = None
    origin_type: str = "student"
    beneficiary: str | None = None
    impact_statement: str | None = None
    institution_id: str | None = None


class ProblemValidate(BaseModel):
    approved: bool
    notes: str | None = None
    make_public: bool = False


class ChallengeCreate(BaseModel):
    title: str
    description: str | None = None
    domain: str | None = None
    institution_id: str | None = None
    problem_statement_id: str | None = None


class ChallengeConfigure(BaseModel):
    rules: str | None = None
    eligibility: str | None = None
    rubric: list[dict] | None = None
    max_team_size: int | None = None
    prizes: list[dict] | None = None
    registration_opens_at: datetime | None = None
    registration_closes_at: datetime | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class ChallengeTeamCreate(BaseModel):
    name: str
    description: str | None = None
    project_id: str | None = None


class ChallengeTeamJoin(BaseModel):
    role: str | None = None


class ChallengeSubmit(BaseModel):
    team_id: str
    title: str
    summary: str | None = None
    artifacts: list[dict] = []


class ExpertInvite(BaseModel):
    expert_user_id: str
    panel_role: str = "expert"
    expertise: str | None = None


class ExpertReview(BaseModel):
    criteria: list[dict]
    comments: str | None = None


class TestPlanCreate(BaseModel):
    title: str
    objectives: str | None = None
    test_cases: list[dict] = []
    environment: str | None = None


class TestRunCreate(BaseModel):
    test_plan_id: str | None = None
    results: list[dict] = []
    notes: str | None = None


class AwardCreate(BaseModel):
    title: str
    award_type: str
    project_id: str | None = None
    challenge_id: str | None = None
    team_id: str | None = None
    recipient_user_id: str | None = None
    description: str | None = None
    position: str | None = None


class IncubationReferralCreate(BaseModel):
    program_name: str
    program_type: str | None = None
    rationale: str | None = None
    milestones: list[dict] = []
    external_contact: str | None = None


class IncubationMilestoneUpdate(BaseModel):
    milestone_index: int
    status: str
    notes: str | None = None


# ── Showcase + sponsorship ──────────────────────────────────────────────────

class PitchCardUpsert(BaseModel):
    public_title: str
    public_summary: str | None = None
    problem_solved: str | None = None
    preview_image_url: str | None = None
    demo_url: str | None = None
    tags: list[str] = []
    domain: str | None = None
    seeking: list[str] = []


class PublicationReview(BaseModel):
    approved: bool
    notes: str | None = None


class TeamConsent(BaseModel):
    granted: bool
    comment: str | None = None


class UnpublishRequest(BaseModel):
    reason: str
    forced: bool = False


class SponsorshipAccept(BaseModel):
    sponsor_external_user_id: str
    support_type: str
    description: str | None = None
    amount: float | None = None
    currency: str = "KES"
    duration: str | None = None
    terms: str | None = None
    engagement_request_id: str | None = None


class SeatingConvene(BaseModel):
    scheduled_at: datetime
    participants: list[dict]
    agenda: str | None = None


class SeatingOutcome(BaseModel):
    outcomes: str


class LetterCreate(BaseModel):
    contents: dict
    document_url: str | None = None


class WitnessRequest(BaseModel):
    letter_id: str | None = None
    notes: str | None = None


# ── AI ──────────────────────────────────────────────────────────────────────

class IdeaRequest(BaseModel):
    domain: str | None = None
    interests: str | None = None
    count: int = 5


class CodeSuggestionRequest(BaseModel):
    question: str
    language: str | None = None


class TestSuggestionRequest(BaseModel):
    description: str


# ── Responses ───────────────────────────────────────────────────────────────

class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_id: str
    title: str
    description: str | None
    project_type: str
    status: str
    visibility: str
    team_status: str
    origin: str
    institution_id: str | None
    unit_id: str | None
    supervisor_id: str | None
    portfolio_eligible: bool
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    status: str = "ok"
    message: str | None = None
