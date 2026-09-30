"""
Module 006 — Projects & Innovation : innovation, challenge, evaluation
panels, awards, incubation, showcase and sponsorship governance entities.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Vocabulary ──────────────────────────────────────────────────────────────
PROBLEM_STATUSES = ("draft", "pending_review", "approved", "rejected", "under_solution", "addressed")
CHALLENGE_STATUSES = ("draft", "configured", "published", "active", "evaluating", "completed")
AWARD_STATUSES = ("issued", "verified", "revoked")
PUBLICATION_STATUSES = ("pending_review", "approved", "rejected", "published", "unpublished")
SPONSORSHIP_STATUSES = (
    "requested", "accepted", "notified", "seating_convened",
    "agreement_forwarded", "witnessed", "active", "completed", "terminated",
)
EXPERT_ROLES = ("chair", "expert", "observer")


class ProblemStatement(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "problem_statements"
    __table_args__ = (
        Index("ix_problem_statements_status", "status"),
        Index("ix_problem_statements_domain", "domain"),
        Index("ix_problem_statements_owner", "submitted_by"),
    )

    submitted_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    institution_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("institutions.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(64), nullable=True)
    origin_type: Mapped[str] = mapped_column(String(32), nullable=False, default="student")
    beneficiary: Mapped[str | None] = mapped_column(String(255), nullable=True)
    impact_statement: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")

    validated_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    validation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    claimed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class InnovationChallenge(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "innovation_challenges"
    __table_args__ = (
        Index("ix_innovation_challenges_status", "status"),
        Index("ix_innovation_challenges_institution", "institution_id"),
    )

    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    institution_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("institutions.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(64), nullable=True)
    problem_statement_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    rules: Mapped[str | None] = mapped_column(Text, nullable=True)
    eligibility: Mapped[str | None] = mapped_column(Text, nullable=True)
    rubric: Mapped[list | None] = mapped_column(JSON, nullable=True)
    max_team_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prizes: Mapped[list | None] = mapped_column(JSON, nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    registration_opens_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    registration_closes_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ChallengeRegistration(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "challenge_registrations"
    __table_args__ = (
        Index("ix_challenge_registrations_challenge", "challenge_id"),
        Index("ix_challenge_registrations_user", "user_id"),
    )

    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    team_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="registered")


class ChallengeTeam(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "challenge_teams"
    __table_args__ = (Index("ix_challenge_teams_challenge", "challenge_id"),)

    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    leader_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    project_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("projects.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="registered")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class ChallengeTeamMember(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "challenge_team_members"
    __table_args__ = (Index("ix_challenge_team_members_team", "team_id"),)

    team_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("challenge_teams.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    role: Mapped[str | None] = mapped_column(String(64), nullable=True)


class ChallengeSubmission(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "challenge_submissions"
    __table_args__ = (Index("ix_challenge_submissions_challenge", "challenge_id"),)

    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False)
    team_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("challenge_teams.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("projects.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifacts: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="submitted")
    score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)


class ChallengeExpert(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "challenge_experts"
    __table_args__ = (Index("ix_challenge_experts_challenge", "challenge_id"),)

    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False)
    expert_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    panel_role: Mapped[str] = mapped_column(String(32), nullable=False, default="expert")
    invited_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="invited")
    expertise: Mapped[str | None] = mapped_column(String(255), nullable=True)


class ChallengeExpertReview(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "challenge_expert_reviews"
    __table_args__ = (
        Index("ix_challenge_expert_reviews_challenge", "challenge_id"),
        Index("ix_challenge_expert_reviews_submission", "submission_id"),
    )

    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False)
    submission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("challenge_submissions.id", ondelete="CASCADE"), nullable=False)
    expert_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    criteria: Mapped[list | None] = mapped_column(JSON, nullable=True)
    score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    max_score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")


class ProjectTestPlan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_test_plans"
    __table_args__ = (Index("ix_project_test_plans_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    objectives: Mapped[str | None] = mapped_column(Text, nullable=True)
    test_cases: Mapped[list | None] = mapped_column(JSON, nullable=True)
    environment: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")


class ProjectTestRun(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_test_runs"
    __table_args__ = (Index("ix_project_test_runs_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    test_plan_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("project_test_plans.id"), nullable=True)
    executed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    results: Mapped[list | None] = mapped_column(JSON, nullable=True)
    passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocked: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")


class ProjectAward(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_awards"
    __table_args__ = (
        Index("ix_project_awards_project", "project_id"),
        Index("ix_project_awards_challenge", "challenge_id"),
    )

    project_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("projects.id"), nullable=True)
    challenge_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("innovation_challenges.id"), nullable=True)
    team_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    recipient_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    recipient_institution_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    award_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    position: Mapped[str | None] = mapped_column(String(32), nullable=True)
    verification_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="issued")
    issued_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class AwardVerificationRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "award_verification_records"
    __table_args__ = (Index("ix_award_verifications_award", "award_id"),)

    award_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("project_awards.id", ondelete="CASCADE"), nullable=False)
    requested_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    verifier_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    method: Mapped[str] = mapped_column(String(64), nullable=False, default="code")
    result: Mapped[str] = mapped_column(String(32), nullable=False, default="valid")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class IncubationReferral(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "incubation_referrals"
    __table_args__ = (Index("ix_incubation_referrals_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    referred_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    program_name: Mapped[str] = mapped_column(String(255), nullable=False)
    program_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    milestones: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="referred")
    external_contact: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class PitchCard(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "pitch_cards"
    __table_args__ = (
        Index("ix_pitch_cards_project", "project_id"),
        Index("ix_pitch_cards_status", "status"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    public_title: Mapped[str] = mapped_column(String(255), nullable=False)
    public_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    problem_solved: Mapped[str | None] = mapped_column(Text, nullable=True)
    preview_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    demo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(64), nullable=True)
    seeking: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PublicationRequest(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "publication_requests"
    __table_args__ = (
        Index("ix_publication_requests_project", "project_id"),
        Index("ix_publication_requests_status", "status"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    pitch_card_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("pitch_cards.id"), nullable=True)
    requested_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")
    team_consents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    institution_review: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    platform_review: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    unpublished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    unpublish_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    unpublish_forced_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class Sponsorship(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sponsorships"
    __table_args__ = (
        Index("ix_sponsorships_project", "project_id"),
        Index("ix_sponsorships_sponsor", "sponsor_user_id"),
        Index("ix_sponsorships_status", "status"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    sponsor_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("external_users.id"), nullable=False)
    institution_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    engagement_request_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    support_type: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="KES")
    duration: Mapped[str | None] = mapped_column(String(64), nullable=True)
    terms: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="requested")
    notified_institution_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    institution_acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SponsorshipSeating(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sponsorship_seatings"
    __table_args__ = (Index("ix_sponsorship_seatings_sponsorship", "sponsorship_id"),)

    sponsorship_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sponsorships.id", ondelete="CASCADE"), nullable=False)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    held_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    participants: Mapped[list | None] = mapped_column(JSON, nullable=True)
    agenda: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcomes: Mapped[str | None] = mapped_column(Text, nullable=True)
    convened_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled")


class LetterOfAgreement(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "letters_of_agreement"
    __table_args__ = (Index("ix_letters_of_agreement_sponsorship", "sponsorship_id"),)

    sponsorship_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sponsorships.id", ondelete="CASCADE"), nullable=False)
    document_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    contents: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    forwarded_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    forwarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    signed_by: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")


class SponsorshipWitness(Base, UUIDMixin, TimestampMixin):
    """Regional / Super Admin witness record — witnesses do not approve."""
    __tablename__ = "sponsorship_witnesses"
    __table_args__ = (
        Index("ix_sponsorship_witnesses_sponsorship", "sponsorship_id"),
        Index("ix_sponsorship_witnesses_user", "witness_user_id"),
    )

    sponsorship_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sponsorships.id", ondelete="CASCADE"), nullable=False)
    letter_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("letters_of_agreement.id"), nullable=True)
    witness_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    witness_role: Mapped[str] = mapped_column(String(32), nullable=False)
    witnessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    log_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
