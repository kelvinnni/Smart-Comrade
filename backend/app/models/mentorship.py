"""
Module 008 — Mentorship.

Internal and external mentors share a single ``MentorProfile``; they
differ in admission, evaluation cadence and AI economy. Certification
runs a seven-stage pathway; relationships are individual (1:1) or
group (time-boxed). Privacy rules live in the services.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Vocabulary ──────────────────────────────────────────────────────────────
MENTOR_CATEGORIES = ("internal", "external")
ARCHETYPES = ("theory_dominant", "practical_dominant", "all_rounder", "balanced")
COMPETENCY_LEVELS = ("developing", "competent", "advanced")
MENTORSHIP_TYPES = (
    "academic", "career", "technical", "entrepreneurship", "research", "innovation",
)
CERTIFICATION_STATUSES = ("candidate", "certified", "suspended", "revoked", "expired")
RELATIONSHIP_STATUSES = ("pending", "active", "suspended", "completed", "terminated")
GROUP_MODES = ("three_day_window", "single_day_session")
GROUP_STATUSES = (
    "requested", "accepted", "declined", "active", "concluded", "cancelled",
)
SESSION_MODES = ("virtual", "physical", "hybrid")
SESSION_STATUSES = ("proposed", "confirmed", "conducted", "completed", "cancelled", "missed")
GOAL_STATUSES = ("proposed", "active", "achieved", "overdue", "cancelled")
EVALUATION_OUTCOMES = (
    "continue", "warn_remediate", "additional_training", "suspend", "remove",
)

# Stage keys of the seven-stage internal certification pathway.
CERTIFICATION_STAGES = (
    "service", "academic_competence", "practical_competence", "training",
    "practical_experience", "panel_recommendation", "code_of_conduct",
)

# Default mentee cap and cooling period (module 8 §8.4).
DEFAULT_MENTEE_CAP = 10
GROUP_COOLING_DAYS = 10
GROUP_MAX_TOTAL_DAYS = 6


class MentorProfile(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_profiles"
    __table_args__ = (
        Index("ix_mentor_profiles_user", "user_id"),
        Index("ix_mentor_profiles_category", "category"),
        Index("ix_mentor_profiles_archetype", "archetype"),
        Index("ix_mentor_profiles_cert_status", "certification_status"),
    )

    # Internal mentors are students — user_id is set. External mentors
    # are PWA accounts — external_user_id is set.
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    external_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    category: Mapped[str] = mapped_column(String(16), nullable=False)

    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    headline: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Display-only affiliation — never a boundary (cross-institution).
    institution_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    institution_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    expertise_fields: Mapped[list | None] = mapped_column(JSON, nullable=True)
    domains: Mapped[list | None] = mapped_column(JSON, nullable=True)
    mentorship_types: Mapped[list | None] = mapped_column(JSON, nullable=True)
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    archetype: Mapped[str] = mapped_column(String(32), nullable=False, default="balanced")
    theory_competency: Mapped[str] = mapped_column(String(16), nullable=False, default="competent")
    practical_competency: Mapped[str] = mapped_column(String(16), nullable=False, default="competent")

    availability: Mapped[str | None] = mapped_column(String(64), nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    max_mentees: Mapped[int] = mapped_column(Integer, nullable=False, default=DEFAULT_MENTEE_CAP)
    current_load: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    certification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="candidate")
    certification_granted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)
    certification_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)
    suspended_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_directory_listed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    average_rating: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    evaluation_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MentorAvailabilitySlot(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_availability_slots"
    __table_args__ = (Index("ix_mentor_availability_profile", "mentor_profile_id"),)

    mentor_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_profiles.id", ondelete="CASCADE"), nullable=False)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)  # 0=Mon
    start_time: Mapped[str] = mapped_column(String(8), nullable=False)  # HH:MM
    end_time: Mapped[str] = mapped_column(String(8), nullable=False)
    slot_type: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class MentorCandidate(Base, UUIDMixin, TimestampMixin):
    """Unit Rep → Mentor pathway candidate record (§16)."""
    __tablename__ = "mentor_candidates"
    __table_args__ = (
        Index("ix_mentor_candidates_user", "user_id"),
        Index("ix_mentor_candidates_status", "status"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    institution_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    identified_reason: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="identified")
    invited_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    invited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    declined_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    mentor_profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("mentor_profiles.id"), nullable=True)
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class MentorCertificationStageRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_certification_stages"
    __table_args__ = (
        Index("ix_mentor_cert_stages_candidate", "candidate_id"),
        Index("ix_mentor_cert_stages_stage", "stage"),
    )

    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_candidates.id", ondelete="CASCADE"), nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    signed_off_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    signed_off_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deferral_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class MentorTrainingModule(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_training_modules"
    __table_args__ = (Index("ix_mentor_training_candidate", "candidate_id"),)

    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_candidates.id", ondelete="CASCADE"), nullable=False)
    module_key: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="not_started")
    assessment_score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MentorSupervisedExperience(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_supervised_experience"
    __table_args__ = (Index("ix_mentor_supervised_candidate", "candidate_id"),)

    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_candidates.id", ondelete="CASCADE"), nullable=False)
    phase: Mapped[str] = mapped_column(String(32), nullable=False)  # shadowing | co_mentoring | supervised_independent
    supervising_mentor_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("mentor_profiles.id"), nullable=True)
    sessions_observed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="in_progress")
    signed_off_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MentorPanelReview(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_panel_reviews"
    __table_args__ = (Index("ix_mentor_panel_reviews_candidate", "candidate_id"),)

    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_candidates.id", ondelete="CASCADE"), nullable=False)
    panel_members: Mapped[list | None] = mapped_column(JSON, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decision: Mapped[str] = mapped_column(String(32), nullable=False, default="recommended")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recommended_archetype: Mapped[str | None] = mapped_column(String(32), nullable=True)


class MentorCodeOfConductSignature(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_conduct_signatures"
    __table_args__ = (Index("ix_mentor_conduct_candidate", "candidate_id"),)

    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_candidates.id", ondelete="CASCADE"), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0")
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    signature_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)


class MentorCertificationEvent(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_certification_events"
    __table_args__ = (
        Index("ix_mentor_cert_events_profile", "mentor_profile_id"),
        Index("ix_mentor_cert_events_type", "event_type"),
    )

    mentor_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_profiles.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    new_expiry: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class MentorshipRelationship(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentorship_relationships"
    __table_args__ = (
        Index("ix_mentorship_rel_mentor", "mentor_profile_id"),
        Index("ix_mentorship_rel_mentee", "mentee_id"),
        Index("ix_mentorship_rel_status", "status"),
    )

    mentor_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_profiles.id"), nullable=False)
    mentee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    mentorship_type: Mapped[str] = mapped_column(String(32), nullable=False, default="academic")

    scope: Mapped[str] = mapped_column(Text, nullable=False)
    scope_history: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")

    requested_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    request_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    declined_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expected_duration: Mapped[str | None] = mapped_column(String(64), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    suspended_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    terminated_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    termination_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notice_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    unit_rep_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    group_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class GroupMentorship(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "group_mentorships"
    __table_args__ = (
        Index("ix_group_mentorships_group", "group_id"),
        Index("ix_group_mentorships_mentor", "mentor_profile_id"),
        Index("ix_group_mentorships_status", "status"),
    )

    group_id: Mapped[str] = mapped_column(String(36), ForeignKey("groups.id"), nullable=False)
    unit_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("units.id"), nullable=True)
    mentor_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_profiles.id"), nullable=False)
    coordinated_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    group_leader_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    need_profile: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    short_term_goals: Mapped[list | None] = mapped_column(JSON, nullable=True)

    proposed_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    proposed_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="requested")
    decline_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    extension_of_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    extension_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    no_show: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    concluded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class GroupMentorshipMember(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "group_mentorship_members"
    __table_args__ = (
        Index("ix_group_mentorship_members_engagement", "engagement_id"),
        Index("ix_group_mentorship_members_user", "user_id"),
    )

    engagement_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("group_mentorships.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    consent_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    counts_against_cap: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class MentorshipSession(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentorship_sessions"
    __table_args__ = (
        Index("ix_mentorship_sessions_relationship", "relationship_id"),
        Index("ix_mentorship_sessions_engagement", "group_engagement_id"),
        Index("ix_mentorship_sessions_status", "status"),
    )

    relationship_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("mentorship_relationships.id"), nullable=True)
    group_engagement_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("group_mentorships.id"), nullable=True)

    proposed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="virtual")
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    virtual_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    conducted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    rescheduled_from: Mapped[str | None] = mapped_column(String(36), nullable=True)

    # Private to the participants. Admin access only under investigation.
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_items: Mapped[list | None] = mapped_column(JSON, nullable=True)
    productivity_block_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class MentorshipGoal(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentorship_goals"
    __table_args__ = (
        Index("ix_mentorship_goals_relationship", "relationship_id"),
        Index("ix_mentorship_goals_engagement", "group_engagement_id"),
        Index("ix_mentorship_goals_status", "status"),
    )

    relationship_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("mentorship_relationships.id"), nullable=True)
    group_engagement_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("group_mentorships.id"), nullable=True)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    proposed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    confirmed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    achieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    overdue_flagged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MentorshipGoalMilestone(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentorship_goal_milestones"
    __table_args__ = (Index("ix_mentorship_milestones_goal", "goal_id"),)

    goal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentorship_goals.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    target_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    completed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    confirmed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)


class MentorshipFeedback(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentorship_feedback"
    __table_args__ = (
        Index("ix_mentorship_feedback_relationship", "relationship_id"),
        Index("ix_mentorship_feedback_about", "about_user_id"),
    )

    relationship_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("mentorship_relationships.id"), nullable=True)
    group_engagement_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    session_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("mentorship_sessions.id"), nullable=True)

    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    about_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    # student_on_mentor | mentor_on_student
    direction: Mapped[str] = mapped_column(String(32), nullable=False)
    is_anonymous: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    helpfulness: Mapped[int | None] = mapped_column(Integer, nullable=True)
    relevance: Mapped[int | None] = mapped_column(Integer, nullable=True)
    professionalism: Mapped[int | None] = mapped_column(Integer, nullable=True)
    responsiveness: Mapped[int | None] = mapped_column(Integer, nullable=True)
    consistency: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overall_rating: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)


class MentorEvaluation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_evaluations"
    __table_args__ = (
        Index("ix_mentor_evaluations_profile", "mentor_profile_id"),
        Index("ix_mentor_evaluations_status", "status"),
    )

    mentor_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_profiles.id", ondelete="CASCADE"), nullable=False)
    evaluation_type: Mapped[str] = mapped_column(String(32), nullable=False, default="semester")
    trigger_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluator_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    evaluator_notes: Mapped[list | None] = mapped_column(JSON, nullable=True)

    area_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    feedback_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")

    mentor_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MentorEvaluationAppeal(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_evaluation_appeals"
    __table_args__ = (Index("ix_mentor_eval_appeals_evaluation", "evaluation_id"),)

    evaluation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("mentor_evaluations.id", ondelete="CASCADE"), nullable=False)
    mentor_profile_id: Mapped[str] = mapped_column(String(36), nullable=False)
    appealed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    panel: Mapped[list | None] = mapped_column(JSON, nullable=True)
    original_outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="submitted")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MentorMisconductInvestigation(Base, UUIDMixin, TimestampMixin):
    """The only path by which administrators may read private content."""
    __tablename__ = "mentor_misconduct_investigations"
    __table_args__ = (
        Index("ix_mentor_misconduct_profile", "mentor_profile_id"),
        Index("ix_mentor_misconduct_status", "status"),
    )

    mentor_profile_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    relationship_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reported_against_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reported_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="opened")
    justification: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_accessed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    parties_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    investigated_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MentorMatchRequest(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_match_requests"
    __table_args__ = (Index("ix_mentor_match_requests_mentee", "mentee_id"),)

    mentee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    group_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    mentorship_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    need_profile: Mapped[str | None] = mapped_column(Text, nullable=True)
    archetype_preference: Mapped[str | None] = mapped_column(String(32), nullable=True)
    expertise_needed: Mapped[list | None] = mapped_column(JSON, nullable=True)
    suggestions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    directed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    directed_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
