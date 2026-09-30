"""
Meeting provider integration + hosting economics + recording consent.

Provider integration:
  Smart Comrade never hosts video. Two tiers:
    Bring Your Own Provider  the lecturer connects their own Zoom or
                             Google account; the platform creates the
                             meeting through the provider API, free.
    Jitsi Hosting            the platform dispatches a Jitsi room and
                             charges per session.

  Credentials are stored per owner (user or institution). They are
  encrypted at rest by the deployment (column exposed as JSONB here).

Recording governance:
  Recording is opt-in and consent-gated. A grant is per participant,
  per recording, and revocable while the retention window is open.
  The recording file lives on the provider; only metadata is stored.

Tables:
  1. meeting_provider_credentials
  2. provider_meetings
  3. meeting_hosting_charges
  4. recording_consent_grants
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


VALID_PROVIDERS = ("zoom", "google_meet", "jitsi")
VALID_CREDENTIAL_STATUSES = ("active", "invalid", "revoked")
VALID_PROVIDER_MEETING_STATUSES = ("created", "started", "ended", "failed")

VALID_CHARGE_STATUSES = ("charged", "refunded", "waived")

VALID_RECORDING_CONSENT_STATUSES = ("granted", "declined", "revoked", "expired")

# Jitsi economics — Kenyan shillings
JITSI_KSHS_PER_30MIN = 25
JITSI_MIN_KSHS = 50          # one-hour class floor
JITSI_MAX_KSHS = 150         # three-hour class ceiling
JITSI_BLOCK_MINUTES = 30
JITSI_MAX_CHARGEABLE_MINUTES = 180
BYO_PROVIDER_COST_KSHS = 0


# ============================================================================
# 1. meeting_provider_credentials
# ============================================================================

class MeetingProviderCredential(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "meeting_provider_credentials"
    __table_args__ = (
        CheckConstraint(
            f"provider IN ({','.join(repr(p) for p in VALID_PROVIDERS)})",
            name="ck_meeting_credential_provider",
        ),
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_CREDENTIAL_STATUSES)})",
            name="ck_meeting_credential_status",
        ),
        Index(
            "ix_meeting_credential_owner_provider",
            "owner_id", "provider", "status",
        ),
        Index("ix_meeting_credential_institution", "institution_id", "provider"),
    )

    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    # Nullable: a lecturer may connect a personal provider account.
    institution_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    provider: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    account_label: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Provider-specific credential material. The deployment is expected to
    # encrypt these at rest; the API never returns raw values.
    credentials_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="active", index=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<MeetingProviderCredential owner={self.owner_id} "
            f"provider={self.provider} status={self.status}>"
        )


# ============================================================================
# 2. provider_meetings
# ============================================================================

class ProviderMeeting(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "provider_meetings"
    __table_args__ = (
        CheckConstraint(
            f"provider IN ({','.join(repr(p) for p in VALID_PROVIDERS)})",
            name="ck_provider_meeting_provider",
        ),
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_PROVIDER_MEETING_STATUSES)})",
            name="ck_provider_meeting_status",
        ),
        Index(
            "ix_provider_meeting_provider_ref",
            "provider", "provider_meeting_id", unique=True,
        ),
        Index("ix_provider_meeting_event", "event_id"),
        Index("ix_provider_meeting_class", "class_id"),
    )

    provider: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    provider_meeting_id: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True,
    )

    # Exactly one of event_id / class_id is set.
    event_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    class_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("event_classes.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    join_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    host_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    passcode: Mapped[str | None] = mapped_column(String(64), nullable=True)

    scheduled_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    scheduled_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="created", index=True,
    )
    provider_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<ProviderMeeting {self.provider}:{self.provider_meeting_id} "
            f"event={self.event_id} class={self.class_id}>"
        )


# ============================================================================
# 3. meeting_hosting_charges
# ============================================================================

class MeetingHostingCharge(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "meeting_hosting_charges"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_CHARGE_STATUSES)})",
            name="ck_hosting_charge_status",
        ),
        CheckConstraint(
            "amount_kshs >= 0", name="ck_hosting_charge_nonnegative",
        ),
        Index("ix_hosting_charge_session", "session_type", "session_id"),
        Index("ix_hosting_charge_status", "status", "created_at"),
    )

    # 'event' | 'class'
    session_type: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    session_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    charged_to_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )

    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    blocks: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    amount_kshs: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="charged", index=True,
    )
    refunded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    refund_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    transaction_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<MeetingHostingCharge {self.session_type}:{self.session_id} "
            f"kshs={self.amount_kshs} status={self.status}>"
        )


# ============================================================================
# 4. recording_consent_grants
# ============================================================================

class RecordingConsentGrant(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "recording_consent_grants"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({','.join(repr(s) for s in VALID_RECORDING_CONSENT_STATUSES)})",
            name="ck_recording_consent_status",
        ),
        Index(
            "ix_recording_consent_event_user", "event_id", "user_id",
            unique=True,
        ),
        Index("ix_recording_consent_status", "status", "created_at"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="granted", index=True,
    )
    granted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    # The retention window: after this date consent can no longer be
    # revoked because the recording has been removed from the provider.
    retention_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True,
    )

    def __repr__(self) -> str:
        return (
            f"<RecordingConsentGrant event={self.event_id} "
            f"user={self.user_id} status={self.status}>"
        )
