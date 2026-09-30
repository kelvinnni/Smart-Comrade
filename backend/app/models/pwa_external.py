"""
Module 013 — PWA & External Engagement.

External users live in their own identity table (``external_users``) with a
linked row in ``users`` for credential/session plumbing. The Relay Service
mediates every cross-boundary interaction; relationships are the only way
an external user reaches a project.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Vocabulary ──────────────────────────────────────────────────────────────
EXTERNAL_USER_TYPES = (
    "lecturer", "senior_lecturer", "alumni", "specialist", "researcher",
    "industry_professional", "investor", "organization", "mentor",
    "community_representative",
)
VERIFICATION_STATES = (
    "unverified", "pending", "under_review", "approved", "rejected",
    "suspended", "revoked",
)
ENGAGEMENT_REQUEST_TYPES = ("contributor", "sponsor")
ENGAGEMENT_REQUEST_STATUSES = (
    "draft", "submitted", "delivered", "under_review", "accepted",
    "declined", "withdrawn", "expired",
)
RELATIONSHIP_TYPES = (
    "contributor", "sponsor", "external_evaluator", "external_mentor",
    "external_supervisor",
)
RELATIONSHIP_STATES = ("pending", "active", "completed", "terminated", "suspended")
OPPORTUNITY_TYPES = (
    "internship", "industrial_attachment", "scholarship", "fellowship",
    "competition", "training_programme", "research", "mentorship_programme",
    "volunteering", "apprenticeship", "employment",
)
OPPORTUNITY_STATES = ("draft", "submitted", "under_review", "published", "expired", "closed")
MODERATION_ACTIONS = ("warning", "rate_limit_reduction", "suspension", "revocation", "legal_referral")

# Engagement-request rate limits (§6.3 / §11.5)
MAX_PENDING_REQUESTS = 5
MAX_REQUESTS_PER_WEEK = 20
MAX_REQUESTS_PER_MONTH = 100
DECLINE_COOLDOWN_DAYS = 30
CONSECUTIVE_DECLINE_COOLING_DAYS = 14
REQUEST_EXPIRY_DAYS = 14
MESSAGES_PER_RELATIONSHIP_PER_DAY = 100
OPPORTUNITIES_PER_MONTH = 10
PROFILE_UPDATES_PER_DAY = 5

REVERIFICATION_INTERVALS_MONTHS: dict[str, int | None] = {
    "lecturer": 12, "senior_lecturer": 12, "industry_professional": 12,
    "investor": 12, "organization": 12, "mentor": 12,
    "alumni": None, "specialist": 24, "researcher": 24,
    "community_representative": 24,
}


class ExternalUser(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_users"
    __table_args__ = (
        Index("ix_external_users_user", "user_id"),
        Index("ix_external_users_type", "external_user_type"),
        Index("ix_external_users_state", "verification_status"),
    )

    # Credential row in `users` (user_type="external"). Nullable so the PWA
    # can hold a record before the credential row is linked.
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, unique=True)

    external_user_type: Mapped[str] = mapped_column(String(32), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    profile_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)

    organization_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role_in_organization: Mapped[str | None] = mapped_column(String(160), nullable=True)
    expertise_areas: Mapped[list | None] = mapped_column(JSON, nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)

    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified")
    verification_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    suspended_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    reputation_score: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    profile_visibility: Mapped[str] = mapped_column(String(32), nullable=False, default="public")
    profile_edits_today: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_profile_edit_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    linked_student_visible_name: Mapped[str | None] = mapped_column(String(255), nullable=True)


class ExternalVerificationDocument(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_verification_documents"
    __table_args__ = (Index("ix_ext_verif_docs_user", "external_user_id"),)

    external_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_users.id", ondelete="CASCADE"), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reference_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="submitted")
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExternalVerificationReview(Base, UUIDMixin, TimestampMixin):
    """Immutable verification record (§3.6)."""
    __tablename__ = "external_verification_reviews"
    __table_args__ = (Index("ix_ext_verif_reviews_user", "external_user_id"),)

    external_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_users.id", ondelete="CASCADE"), nullable=False)
    user_type: Mapped[str] = mapped_column(String(32), nullable=False)
    documents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    reviewers: Mapped[list | None] = mapped_column(JSON, nullable=True)
    review_timeline: Mapped[list | None] = mapped_column(JSON, nullable=True)
    reviewer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    reviewer_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)
    automated_checks: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ExternalEngagementRequest(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_engagement_requests"
    __table_args__ = (
        Index("ix_ext_engagement_user", "external_user_id"),
        Index("ix_ext_engagement_project", "project_id"),
        Index("ix_ext_engagement_status", "status"),
    )

    external_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_users.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False)
    pitch_card_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("pitch_cards.id"), nullable=True)

    request_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")

    # Contributor fields
    expertise: Mapped[list | None] = mapped_column(JSON, nullable=True)
    background: Mapped[str | None] = mapped_column(Text, nullable=True)
    why_contribute: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_add: Mapped[str | None] = mapped_column(Text, nullable=True)
    commitment_level: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Sponsor fields
    organization_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    support_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    proposed_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="KES")
    terms: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration: Mapped[str | None] = mapped_column(String(64), nullable=True)

    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExternalRelationship(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_relationships"
    __table_args__ = (
        Index("ix_ext_relationships_user", "external_user_id"),
        Index("ix_ext_relationships_project", "project_id"),
        Index("ix_ext_relationships_status", "status"),
    )

    engagement_request_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("external_engagement_requests.id"), nullable=True)
    external_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_users.id"), nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False)

    relationship_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    terms: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    granted_permissions: Mapped[list | None] = mapped_column(JSON, nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    terminated_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    termination_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    suspended_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    external_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    internal_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class RelayMessage(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "relay_messages"
    __table_args__ = (
        Index("ix_relay_messages_relationship", "relationship_id"),
        Index("ix_relay_messages_sender", "sender_user_id"),
    )

    relationship_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_relationships.id", ondelete="CASCADE"), nullable=False)
    sender_side: Mapped[str] = mapped_column(String(16), nullable=False)  # external | internal
    sender_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    recipient_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    attachments: Mapped[list | None] = mapped_column(JSON, nullable=True)
    flagged_for_moderation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    flag_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(16), nullable=False, default="clear")
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RelayAuditLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "relay_audit_logs"
    __table_args__ = (
        Index("ix_relay_audit_relationship", "relationship_id"),
        Index("ix_relay_audit_user", "external_user_id"),
    )

    relationship_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    external_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    reject_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ExternalOpportunity(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_opportunities"
    __table_args__ = (
        Index("ix_external_opportunities_poster", "external_user_id"),
        Index("ix_external_opportunities_status", "status"),
        Index("ix_external_opportunities_type", "opportunity_type"),
    )

    external_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_users.id", ondelete="CASCADE"), nullable=False)
    opportunity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    organization_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_remote: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    eligibility: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    requirements: Mapped[list | None] = mapped_column(JSON, nullable=True)
    benefits: Mapped[str | None] = mapped_column(Text, nullable=True)
    application_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration: Mapped[str | None] = mapped_column(String(64), nullable=True)
    terms: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    institution_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    matched_programmes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ExternalOpportunityMatch(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_opportunity_matches"
    __table_args__ = (
        Index("ix_ext_opportunity_matches_opportunity", "opportunity_id"),
        Index("ix_ext_opportunity_matches_student", "student_id"),
    )

    opportunity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_opportunities.id", ondelete="CASCADE"), nullable=False)
    student_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    match_score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    match_reasons: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="suggested")
    # Whether the student consented to share their profile with the poster
    shared_with_poster: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    shared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExternalModerationAction(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_moderation_actions"
    __table_args__ = (
        Index("ix_ext_moderation_user", "external_user_id"),
        Index("ix_ext_moderation_status", "status"),
    )

    external_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_users.id", ondelete="CASCADE"), nullable=False)
    action_type: Mapped[str] = mapped_column(String(32), nullable=False)
    trigger: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    related_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    related_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    issued_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExternalModerationAppeal(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_moderation_appeals"
    __table_args__ = (Index("ix_ext_moderation_appeals_action", "moderation_action_id"),)

    moderation_action_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_moderation_actions.id", ondelete="CASCADE"),
        nullable=False)
    external_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="submitted")
    reviewer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExternalAbuseSignal(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_abuse_signals"
    __table_args__ = (Index("ix_ext_abuse_user", "external_user_id"),)

    external_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    signal_type: Mapped[str] = mapped_column(String(64), nullable=False)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    device_fingerprint: Mapped[str | None] = mapped_column(String(128), nullable=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="low")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    action_taken: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExternalConsentRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "external_consent_records"
    __table_args__ = (
        Index("ix_ext_consent_user", "external_user_id"),
        Index("ix_ext_consent_object", "object_type", "object_id"),
    )

    external_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("external_users.id", ondelete="CASCADE"), nullable=False)
    consent_type: Mapped[str] = mapped_column(String(32), nullable=False)
    object_type: Mapped[str] = mapped_column(String(32), nullable=False)
    object_id: Mapped[str] = mapped_column(String(36), nullable=False)
    scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="granted")
    granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
