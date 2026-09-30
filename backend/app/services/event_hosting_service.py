"""
Meeting hosting economics.

Two tiers:

  Bring Your Own Provider (BYO)   Free. The lecturer connects their own
                                  Zoom or Google account. Nothing is
                                  charged.

  Jitsi Hosting                   KSh 25 per 30-minute block, KSh 50
                                  minimum (one-hour class), KSh 150
                                  maximum (three-hour class). Charged at
                                  session creation, refunded if cancelled
                                  more than four hours before the session
                                  or if the session never starts.

The economics only work if Jitsi runs on a cheap-egress host (Hetzner,
OVH, similar) rather than AWS. This service models the pricing; it does
not choose the host.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.event_meeting import (
    BYO_PROVIDER_COST_KSHS,
    JITSI_BLOCK_MINUTES,
    JITSI_KSHS_PER_30MIN,
    JITSI_MAX_CHARGEABLE_MINUTES,
    JITSI_MAX_KSHS,
    JITSI_MIN_KSHS,
    MeetingHostingCharge,
)


logger = logging.getLogger(__name__)

REFUND_WINDOW_HOURS = 4


class EventHostingError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ============================================================================
# Pricing
# ============================================================================

def quote(*, provider: str, duration_minutes: int) -> dict:
    """
    Return the price of a session. BYO providers are free; Jitsi is
    priced per 30-minute block, floored at 50 and capped at 150.
    """
    if duration_minutes <= 0:
        raise EventHostingError("duration_minutes must be positive.", 400)

    if provider != "jitsi":
        return {
            "provider": provider,
            "is_byo": True,
            "duration_minutes": duration_minutes,
            "blocks": 0,
            "amount_kshs": BYO_PROVIDER_COST_KSHS,
        }

    chargeable = min(duration_minutes, JITSI_MAX_CHARGEABLE_MINUTES)
    blocks = max(
        1, (chargeable + JITSI_BLOCK_MINUTES - 1) // JITSI_BLOCK_MINUTES,
    )
    raw = blocks * JITSI_KSHS_PER_30MIN
    amount = max(JITSI_MIN_KSHS, min(raw, JITSI_MAX_KSHS))
    return {
        "provider": "jitsi",
        "is_byo": False,
        "duration_minutes": chargeable,
        "blocks": blocks,
        "amount_kshs": amount,
    }


# ============================================================================
# Charging
# ============================================================================

def charge_session(
    db: Session, *,
    session_type: str,
    session_id: str,
    provider: str,
    duration_minutes: int,
    charged_to_id: str | None = None,
    transaction_id: str | None = None,
) -> MeetingHostingCharge | None:
    """
    Charge a session at creation. BYO sessions create no charge row and
    return None. Idempotent per session: an existing non-refunded charge
    is returned unchanged.
    """
    if session_type not in ("event", "class"):
        raise EventHostingError(
            f"session_type must be 'event' or 'class', got '{session_type}'.",
            400,
        )

    existing = (
        db.query(MeetingHostingCharge)
        .filter(
            MeetingHostingCharge.session_type == session_type,
            MeetingHostingCharge.session_id == session_id,
            MeetingHostingCharge.status == "charged",
        )
        .first()
    )
    if existing:
        return existing

    q = quote(provider=provider, duration_minutes=duration_minutes)
    if q["is_byo"]:
        logger.info(
            "[event.hosting] BYO %s session %s — no charge.",
            session_type, session_id,
        )
        return None

    charge = MeetingHostingCharge(
        session_type=session_type,
        session_id=session_id,
        charged_to_id=charged_to_id,
        duration_minutes=q["duration_minutes"],
        blocks=q["blocks"],
        amount_kshs=q["amount_kshs"],
        status="charged",
        transaction_id=transaction_id,
    )
    db.add(charge)
    db.commit()
    db.refresh(charge)
    logger.info(
        "[event.hosting] charged %s KSh %d for %s %s",
        session_type, q["amount_kshs"], session_type, session_id,
    )
    return charge


# ============================================================================
# Refunds
# ============================================================================

def refund_charge(
    db: Session, *, charge: MeetingHostingCharge, reason: str,
) -> MeetingHostingCharge:
    if charge.status == "refunded":
        return charge
    charge.status = "refunded"
    charge.refunded_at = _now()
    charge.refund_reason = reason
    db.commit()
    db.refresh(charge)
    logger.info(
        "[event.hosting] refunded KSh %d (%s)", charge.amount_kshs, reason,
    )
    return charge


def refund_session(
    db: Session, *,
    session_type: str,
    session_id: str,
    starts_at: datetime,
    cancelled: bool,
    started: bool,
    now: datetime | None = None,
) -> MeetingHostingCharge | None:
    """
    Refund if the session was cancelled more than four hours before it
    started, or if it never started at all.
    """
    now = now or _now()
    charge = (
        db.query(MeetingHostingCharge)
        .filter(
            MeetingHostingCharge.session_type == session_type,
            MeetingHostingCharge.session_id == session_id,
            MeetingHostingCharge.status == "charged",
        )
        .first()
    )
    if not charge:
        return None

    if not started:
        return refund_charge(
            db, charge=charge, reason="Session never started.",
        )
    if cancelled and now <= _aware(starts_at) - timedelta(
        hours=REFUND_WINDOW_HOURS,
    ):
        return refund_charge(
            db, charge=charge,
            reason=f"Cancelled more than {REFUND_WINDOW_HOURS}h before start.",
        )
    return charge


def list_charges(
    db: Session, *,
    session_type: str | None = None,
    session_id: str | None = None,
    status: str | None = None,
    limit: int = 200,
) -> list[MeetingHostingCharge]:
    q = db.query(MeetingHostingCharge)
    if session_type:
        q = q.filter(MeetingHostingCharge.session_type == session_type)
    if session_id:
        q = q.filter(MeetingHostingCharge.session_id == session_id)
    if status:
        q = q.filter(MeetingHostingCharge.status == status)
    return (
        q.order_by(MeetingHostingCharge.created_at.desc())
        .limit(limit)
        .all()
    )
