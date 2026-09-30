"""
Module 014 — System Administration extensions.

Database-backed pricing, environment/secret configuration with a 30-day
review cycle, idempotency, envelope encryption key management, controlled
regional rollout with kill switches, reporting/exports, content moderation
and security incident management. Super Administrator domain.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


# ── Vocabulary ──────────────────────────────────────────────────────────────
ENVIRONMENTS = ("sandbox", "staging", "production")
FEE_STATUSES = ("scheduled", "active", "expired", "inactive")
CONFIG_STATUSES = ("active", "inactive", "rotated", "expired")
ROLLOUT_STATES = ("disabled", "internal", "pilot", "waitlist", "general", "paused")
ROLLOUT_SCOPES = ("global", "region", "county", "institution", "user")
KILL_SWITCH_SCOPES = ("module", "feature", "region", "institution")
ENCRYPTION_KEY_STATUSES = ("active", "rotating", "retired", "revoked")
IDEMPOTENCY_STATES = ("in_progress", "completed", "conflict")
REPORT_TYPES = (
    "users", "academics", "finances", "engagement", "security", "governance",
    "institutions",
)
REPORT_FORMATS = ("pdf", "csv", "xlsx", "json")
EXPORT_TYPES = (
    "user", "academic", "group", "assessment", "project", "financial",
)
INCIDENT_SEVERITIES = ("low", "medium", "high", "critical")
INCIDENT_STATUSES = ("open", "contained", "investigating", "resolved", "closed")

# Review / rotation cadences (Module 014 updates).
CONFIG_REVIEW_DAYS = 30
ENCRYPTION_ROTATION_DAYS = 90
ENCRYPTION_ROTATION_WARNING_DAYS = 30
HIGH_RISK_SECRET_KEYS = (
    "mpesa_consumer_secret", "mpesa_passkey", "payment_webhook_secret",
    "card_gateway_api_key", "kms_master_key_ref", "jitsi_jwt_secret",
)


class FeeSchedule(Base, UUIDMixin, TimestampMixin):
    """Versioned, environment-scoped price. Never hard-deleted."""
    __tablename__ = "fee_schedules"
    __table_args__ = (
        Index("ix_fee_schedules_name", "fee_name"),
        Index("ix_fee_schedules_env", "environment"),
        Index("ix_fee_schedules_status", "status"),
        Index("ix_fee_schedules_window", "fee_name", "environment", "effective_from"),
    )

    fee_name: Mapped[str] = mapped_column(
        String(128), nullable=False,
        doc="Canonical fee key — e.g. group_subscription_monthly")
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="KES")
    environment: Mapped[str] = mapped_column(String(16), nullable=False, default="production")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="scheduled")
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    scope_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    delete_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class EnvironmentConfig(Base, UUIDMixin, TimestampMixin):
    """Environment-specific provider credential / setting (encrypted at rest)."""
    __tablename__ = "environment_configs"
    __table_args__ = (
        Index("ix_environment_configs_env", "environment"),
        Index("ix_environment_configs_key", "config_key"),
        Index("ix_environment_configs_status", "status"),
    )

    environment: Mapped[str] = mapped_column(String(16), nullable=False)
    config_key: Mapped[str] = mapped_column(String(128), nullable=False)
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)

    value_plain: Mapped[str | None] = mapped_column(Text, nullable=True)
    value_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_dek: Mapped[str | None] = mapped_column(Text, nullable=True)
    encryption_key_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    is_secret: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_high_risk: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    scope_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    review_days: Mapped[int] = mapped_column(Integer, nullable=False, default=CONFIG_REVIEW_DAYS)
    rotation_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_rotated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    updated_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    delete_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class IdempotencyKey(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "idempotency_keys"
    __table_args__ = (
        Index("ix_idempotency_keys_key", "idempotency_key", unique=True),
        Index("ix_idempotency_keys_user", "user_id"),
        Index("ix_idempotency_keys_expiry", "expires_at"),
    )

    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    endpoint: Mapped[str] = mapped_column(String(255), nullable=False)
    method: Mapped[str] = mapped_column(String(8), nullable=False, default="POST")
    request_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)

    state: Mapped[str] = mapped_column(String(16), nullable=False, default="in_progress")
    response_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_body: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    resource_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    replay_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ProcessedWebhook(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "processed_webhooks"
    __table_args__ = (
        Index("ix_processed_webhooks_event", "provider", "event_id", unique=True),
        Index("ix_processed_webhooks_ref", "provider_reference"),
    )

    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    signature_valid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="processed")
    duplicate_of: Mapped[str | None] = mapped_column(String(36), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class EncryptionKey(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "encryption_keys"
    __table_args__ = (Index("ix_encryption_keys_status", "status"),)

    kms_provider: Mapped[str] = mapped_column(String(32), nullable=False)
    kms_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    key_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    purpose: Mapped[str] = mapped_column(String(64), nullable=False, default="envelope_dek_wrap")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")

    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rotated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_rotation_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class EncryptedSecret(Base, UUIDMixin, TimestampMixin):
    """Envelope-encrypted sensitive value (e.g. a gateway card token)."""
    __tablename__ = "encrypted_secrets"
    __table_args__ = (
        Index("ix_encrypted_secrets_owner", "owner_type", "owner_id"),
        Index("ix_encrypted_secrets_field", "field_name"),
    )

    owner_type: Mapped[str] = mapped_column(String(32), nullable=False)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False)
    field_name: Mapped[str] = mapped_column(String(64), nullable=False)

    ciphertext: Mapped[str] = mapped_column(Text, nullable=False)
    encrypted_dek: Mapped[str] = mapped_column(Text, nullable=False)
    key_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("encryption_keys.id"), nullable=True)
    algorithm: Mapped[str] = mapped_column(String(32), nullable=False, default="AES-256-GCM")
    masked_hint: Mapped[str | None] = mapped_column(String(64), nullable=True)

    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    last_decrypted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_decrypted_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    decryption_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoke_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class EncryptionEvent(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "encryption_events"
    __table_args__ = (Index("ix_encryption_events_key", "key_id"),)

    key_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    secret_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class RolloutConfig(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "rollout_configs"
    __table_args__ = (
        Index("ix_rollout_configs_scope", "scope_type", "scope_id"),
        Index("ix_rollout_configs_state", "state"),
    )

    scope_type: Mapped[str] = mapped_column(String(16), nullable=False, default="global")
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="disabled")

    enabled_modules: Mapped[list | None] = mapped_column(JSON, nullable=True)
    enabled_features: Mapped[list | None] = mapped_column(JSON, nullable=True)
    disabled_features: Mapped[list | None] = mapped_column(JSON, nullable=True)
    pricing_environment: Mapped[str] = mapped_column(String(16), nullable=False, default="production")
    payment_environment: Mapped[str] = mapped_column(String(16), nullable=False, default="production")

    effective_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    delete_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class RolloutChangeLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "rollout_change_logs"
    __table_args__ = (Index("ix_rollout_change_logs_config", "rollout_config_id"),)

    rollout_config_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    scope_type: Mapped[str] = mapped_column(String(16), nullable=False)
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    old_state: Mapped[str | None] = mapped_column(String(16), nullable=True)
    new_state: Mapped[str] = mapped_column(String(16), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class KillSwitch(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "kill_switches"
    __table_args__ = (
        Index("ix_kill_switches_target", "target_type", "target_id"),
        Index("ix_kill_switches_active", "is_active"),
    )

    target_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[str] = mapped_column(String(64), nullable=False)
    scope_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    reason: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="critical")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    activated_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    activated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deactivated_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deactivation_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class PlatformReport(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "platform_reports"
    __table_args__ = (
        Index("ix_platform_reports_type", "report_type"),
        Index("ix_platform_reports_status", "status"),
    )

    report_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scope_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    fmt: Mapped[str] = mapped_column(String(8), nullable=False, default="json")
    parameters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="requested")
    result_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    generated_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    scheduled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    schedule_cron: Mapped[str | None] = mapped_column(String(64), nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DataExportJob(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "data_export_jobs"
    __table_args__ = (Index("ix_data_export_jobs_type", "export_type"),)

    export_type: Mapped[str] = mapped_column(String(32), nullable=False)
    fmt: Mapped[str] = mapped_column(String(8), nullable=False, default="csv")
    filters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    scope_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    record_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    requested_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ContentModerationCase(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "content_moderation_cases"
    __table_args__ = (
        Index("ix_content_moderation_status", "status"),
        Index("ix_content_moderation_target", "content_type", "content_id"),
    )

    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    content_id: Mapped[str] = mapped_column(String(36), nullable=False)
    reported_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    assigned_to: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    action: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    appeal_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    appeal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    appeal_outcome: Mapped[str | None] = mapped_column(Text, nullable=True)


class SecurityIncident(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "security_incidents"
    __table_args__ = (
        Index("ix_security_incidents_status", "status"),
        Index("ix_security_incidents_severity", "severity"),
    )

    incident_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    classification: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    contained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    reported_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    assigned_to: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    response_actions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    related: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    lessons_learned: Mapped[str | None] = mapped_column(Text, nullable=True)
