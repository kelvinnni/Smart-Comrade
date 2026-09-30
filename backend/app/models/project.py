"""
Module 006 — Projects & Innovation : core entities.

Covers the project container, its team, workspace, milestones,
documentation, submissions, evaluations and the student portfolio.
Innovation / challenge / showcase entities live in
``app/models/project_innovation.py``.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Vocabulary ──────────────────────────────────────────────────────────────
PROJECT_TYPES = ("academic", "innovation", "research", "community")
PROJECT_STATUSES = ("proposed", "active", "submitted", "completed", "archived", "cancelled")
PROJECT_VISIBILITIES = (
    "private", "group", "institution", "cross_institution", "public",
)
PROJECT_ORIGINS = (
    "course_assigned", "problem_linked", "challenge_linked", "student_initiated",
    "institution_sponsored", "mentor_initiated", "community_requested",
)
TEAM_STATUSES = (
    "forming", "open", "complete", "under_staffed", "closed", "dissolved",
)
PROJECT_ROLES = (
    "leader", "developer", "researcher", "designer", "analyst",
    "documentation_lead", "tester", "presenter", "other",
)
MEMBER_STATUSES = ("invited", "active", "removed", "left")
RECRUITMENT_MODES = (
    "open", "invitation_only", "application", "assignment",
    "challenge_bound", "problem_bound",
)
MILESTONE_STATUSES = ("created", "in_progress", "completed", "reviewed")
SUBMISSION_STATUSES = (
    "draft", "marked_for_evaluation", "locked", "resubmitted",
)
EVALUATION_STATUSES = ("assigned", "in_progress", "completed", "appealed", "corrected", "confirmed")


class Project(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "projects"
    __table_args__ = (
        Index("ix_projects_owner", "owner_id"),
        Index("ix_projects_institution", "institution_id"),
        Index("ix_projects_unit", "unit_id"),
        Index("ix_projects_status", "status"),
        Index("ix_projects_visibility", "visibility"),
        Index("ix_projects_type", "project_type"),
    )

    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)

    # Academic context (optional beyond institution/school/course)
    institution_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("institutions.id"), nullable=True)
    school_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("schools.id"), nullable=True)
    course_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("courses.id"), nullable=True)
    unit_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("units.id"), nullable=True)
    semester_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("semesters.id"), nullable=True)
    group_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("groups.id"), nullable=True)
    year_level: Mapped[int | None] = mapped_column(Integer, nullable=True)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    project_type: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")
    visibility: Mapped[str] = mapped_column(String(32), nullable=False, default="private")
    origin: Mapped[str] = mapped_column(String(32), nullable=False, default="student_initiated")
    team_status: Mapped[str] = mapped_column(String(32), nullable=False, default="forming")
    domain: Mapped[str | None] = mapped_column(String(64), nullable=True)
    engagement_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    supervision: Mapped[str | None] = mapped_column(String(32), nullable=True)

    recruitment_modes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    skill_needs: Mapped[list | None] = mapped_column(JSON, nullable=True)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)

    supervisor_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True)
    linked_problem_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    linked_challenge_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    # Assessment / grading bridge
    assessment_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("assessments.id"), nullable=True)

    portfolio_eligible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_external_visible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    last_activity_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)
    completion_confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)
    archived_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProjectMember(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_members"
    __table_args__ = (
        Index("ix_project_members_project", "project_id"),
        Index("ix_project_members_user", "user_id"),
        Index("ix_project_members_unique", "project_id", "user_id", unique=True),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    roles: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    is_external: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    external_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    removal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    contribution_score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)


class ProjectRoleHistory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_role_history"
    __table_args__ = (
        Index("ix_project_role_history_project", "project_id"),
        Index("ix_project_role_history_user", "user_id"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    assigned_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProjectInvitation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_invitations"
    __table_args__ = (
        Index("ix_project_invitations_project", "project_id"),
        Index("ix_project_invitations_invitee", "invitee_id"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    invitee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    invited_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    proposed_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProjectJoinRequest(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_join_requests"
    __table_args__ = (
        Index("ix_project_join_requests_project", "project_id"),
        Index("ix_project_join_requests_applicant", "applicant_id"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    applicant_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    recruitment_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    motivation: Mapped[str | None] = mapped_column(Text, nullable=True)
    skills: Mapped[list | None] = mapped_column(JSON, nullable=True)
    requested_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    decided_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProjectMilestone(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_milestones"
    __table_args__ = (Index("ix_project_milestones_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsible_member_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    expected_deliverables: Mapped[str | None] = mapped_column(Text, nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="created")
    completion_evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProjectTask(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_tasks"
    __table_args__ = (
        Index("ix_project_tasks_project", "project_id"),
        Index("ix_project_tasks_assignee", "assignee_id"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    assignee_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="todo")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProjectProgressUpdate(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_progress_updates"
    __table_args__ = (Index("ix_project_progress_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[list | None] = mapped_column(JSON, nullable=True)
    milestone_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class ProjectDocumentation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_documentation"
    __table_args__ = (
        Index("ix_project_documentation_project", "project_id"),
        Index("ix_project_documentation_kind", "doc_kind"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    # structured | technical | repository
    doc_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    section: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProjectDocumentationVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_documentation_versions"
    __table_args__ = (Index("ix_project_doc_versions_doc", "documentation_id"),)

    documentation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("project_documentation.id", ondelete="CASCADE"),
        nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)


class ProjectFile(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_files"
    __table_args__ = (Index("ix_project_files_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    uploader_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_version_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    scan_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")


class ProjectSubmission(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_submissions"
    __table_args__ = (
        Index("ix_project_submissions_project", "project_id"),
        Index("ix_project_submissions_status", "status"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    submitted_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    files: Mapped[list | None] = mapped_column(JSON, nullable=True)
    documentation_links: Mapped[list | None] = mapped_column(JSON, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    marked_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    marked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    marking_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    locked_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resubmission_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    superseded_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class ProjectEvaluation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_evaluations"
    __table_args__ = (
        Index("ix_project_evaluations_project", "project_id"),
        Index("ix_project_evaluations_evaluator", "evaluator_id"),
        Index("ix_project_evaluations_status", "status"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    submission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("project_submissions.id"), nullable=False)
    evaluator_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    rubric: Mapped[list | None] = mapped_column(JSON, nullable=True)
    score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    max_score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="assigned")
    decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Appeals
    appeal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    appealed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    appeal_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    appeal_panel: Mapped[list | None] = mapped_column(JSON, nullable=True)
    appeal_outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    appeal_corrected_score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)


class ProjectContributionScore(Base, UUIDMixin, TimestampMixin):
    """Individual contribution evaluation (G3) — one row per member."""
    __tablename__ = "project_contribution_scores"
    __table_args__ = (
        Index("ix_project_contribution_project", "project_id"),
        Index("ix_project_contribution_member", "member_id"),
    )

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    evaluation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("project_evaluations.id", ondelete="CASCADE"),
        nullable=False)
    member_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    max_score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    justification: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ProjectPeerRating(Base, UUIDMixin, TimestampMixin):
    """Optional, lightly weighted peer rating (B / 3.7)."""
    __tablename__ = "project_peer_ratings"
    __table_args__ = (Index("ix_project_peer_ratings_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    rater_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    ratee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    rating: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)


class PortfolioItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "portfolio_items"
    __table_args__ = (
        Index("ix_portfolio_items_user", "user_id"),
        Index("ix_portfolio_items_project", "project_id"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    project_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("projects.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    item_type: Mapped[str] = mapped_column(String(32), nullable=False, default="project")
    artifact_refs: Mapped[list | None] = mapped_column(JSON, nullable=True)
    visibility: Mapped[str] = mapped_column(String(32), nullable=False, default="private")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="added")
    shared_with: Mapped[list | None] = mapped_column(JSON, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verification_code: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True)


class ProjectDiscussion(Base, UUIDMixin, TimestampMixin):
    """Project-scoped discussion thread (§4.1)."""
    __tablename__ = "project_discussions"
    __table_args__ = (Index("ix_project_discussions_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    parent_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("project_discussions.id"), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(16), nullable=False, default="clear")


class ProjectAnnouncement(Base, UUIDMixin, TimestampMixin):
    """Project announcement, published by owner or supervisor (§4.4)."""
    __tablename__ = "project_announcements"
    __table_args__ = (Index("ix_project_announcements_project", "project_id"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="normal")
    notification_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class ProjectConsent(Base, UUIDMixin, TimestampMixin):
    """Consent chain records (showcase publication + external engagement)."""
    __tablename__ = "project_consents"
    __table_args__ = (
        Index("ix_project_consents_object", "object_type", "object_id"),
        Index("ix_project_consents_user", "user_id"),
    )

    object_type: Mapped[str] = mapped_column(String(32), nullable=False)
    object_id: Mapped[str] = mapped_column(String(36), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    party_role: Mapped[str] = mapped_column(String(32), nullable=False)
    consent_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="granted")
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
