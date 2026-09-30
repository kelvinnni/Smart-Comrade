"""Module 014 — System Administration extensions : request schemas."""
from datetime import datetime

from pydantic import BaseModel, Field


# ── Pricing ─────────────────────────────────────────────────────────────────

class FeeSet(BaseModel):
    fee_name: str
    amount: float = Field(..., ge=0)
    environment: str = "production"
    effective_from: datetime | None = None
    reason: str = Field(..., min_length=5)
    currency: str = "KES"
    scope_type: str | None = None
    scope_id: str | None = None
    replace_from_now: bool = True


class FeeDelete(BaseModel):
    reason: str = Field(..., min_length=5)


class AmountVerify(BaseModel):
    fee_name: str
    amount: float
    environment: str = "production"


# ── Environment configuration ───────────────────────────────────────────────

class EnvironmentConfigSet(BaseModel):
    config_key: str
    value: str
    environment: str = "production"
    provider: str | None = None
    is_secret: bool = True
    scope_type: str | None = None
    scope_id: str | None = None
    rotation_days: int | None = None


class EnvironmentConfigRotate(BaseModel):
    new_value: str
    reason: str | None = None


class EnvironmentConfigDelete(BaseModel):
    reason: str = Field(..., min_length=5)


# ── Idempotency ─────────────────────────────────────────────────────────────

class IdempotencyTtl(BaseModel):
    hours: int = Field(..., ge=1, le=720)


# ── Rollout and kill switches ───────────────────────────────────────────────

class RolloutUpsert(BaseModel):
    state: str
    scope_type: str = "global"
    scope_id: str | None = None
    enabled_modules: list[str] | None = None
    enabled_features: list[str] | None = None
    disabled_features: list[str] | None = None
    pricing_environment: str = "production"
    payment_environment: str = "production"
    effective_from: datetime | None = None
    reason: str = Field(..., min_length=5)


class RolloutDelete(BaseModel):
    reason: str = Field(..., min_length=5)


class KillSwitchActivate(BaseModel):
    target_type: str
    target_id: str
    reason: str = Field(..., min_length=5)
    severity: str = "critical"
    scope_type: str | None = None
    scope_id: str | None = None


class KillSwitchDeactivate(BaseModel):
    note: str | None = None


# ── Reports, exports, moderation, incidents ─────────────────────────────────

class ReportRequest(BaseModel):
    report_type: str
    fmt: str = "json"
    scope_type: str | None = None
    scope_id: str | None = None
    parameters: dict | None = None
    scheduled: bool = False
    schedule_cron: str | None = None


class ExportRequest(BaseModel):
    export_type: str
    fmt: str = "csv"
    filters: dict | None = None
    scope_type: str | None = None
    scope_id: str | None = None


class ModerationCaseCreate(BaseModel):
    content_type: str
    content_id: str
    reason: str
    evidence: dict | None = None


class ModerationCaseDecide(BaseModel):
    action: str
    action_reason: str | None = None


class ModerationCaseAppeal(BaseModel):
    reason: str


class ModerationCaseAppealDecide(BaseModel):
    outcome: str
    notes: str | None = None


class IncidentCreate(BaseModel):
    incident_type: str
    title: str
    description: str | None = None
    severity: str = "medium"
    related: dict | None = None
    detected_at: datetime | None = None


class IncidentAdvance(BaseModel):
    status: str
    note: str | None = None
    assigned_to: str | None = None


class IncidentLessons(BaseModel):
    lessons: str


# ── Encrypted secret storage ────────────────────────────────────────────────

class SecretStore(BaseModel):
    owner_type: str
    owner_id: str
    field_name: str
    plaintext: str
    expires_at: datetime | None = None


class SecretRevoke(BaseModel):
    reason: str = Field(..., min_length=5)
