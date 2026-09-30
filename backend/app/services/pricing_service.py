"""
Module 014 — admin-controlled pricing.

Prices move out of code constants into versioned, environment-scoped
``FeeSchedule`` rows. Callers stop reading ``FEE_AMOUNTS`` and call
``get_fee(name, environment, at)`` instead. Nothing is ever hard-deleted:
superseded rows keep an ``effective_to`` so historical invoices and audit
records still make sense.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.financial import FEE_AMOUNTS
from app.models.platform_admin import (
    CONFIG_REVIEW_DAYS, ENVIRONMENTS, FeeSchedule,
)
from app.services import platform_notification_service as pnotify
from app.services.role_service import resolve_user_permissions

# Transaction-type code aliases so existing services can migrate gradually.
# Keyed by the value of the financial module's TXN_* constants, so a fee
# scheduled under either spelling is the same fee.
_TXN_ALIASES: dict[str, str] = {
    "group_subscription": "group_subscription_monthly",
    "group_subscription_annual": "group_subscription_annual",
    "solo_subscription": "solo_subscription_monthly",
    "solo_subscription_annual": "solo_subscription_annual",
    "extra_member_fee": "extra_member_fee",
    "event_advertisement_public": "event_ad_public",
    "event_advertisement_county": "event_ad_county",
    "event_advertisement_national": "event_ad_national",
    "nomination_fee_school": "nomination_school",
    "nomination_fee_institution": "nomination_institution",
    "nomination_fee_county": "nomination_county",
    "club_election_fee": "club_election_fee",
    "club_promotion_fee": "club_promotion_fee",
    "transfer_fee_ordinary": "transfer_ordinary",
    "transfer_fee_elected": "transfer_elected",
    "group_to_solo_exit_fee": "group_to_solo_exit",
    "group_leader_vacancy_fee": "group_leader_vacancy",
}

# Canonical fee name -> legacy transaction-type code (for the bootstrap
# fallback when the caller still speaks in canonical names).
_FEE_TO_TXN: dict[str, str] = {v: k for k, v in _TXN_ALIASES.items()}

# Canonical fee names used by the platform. Transaction-type codes are
# mapped onto these so existing services can migrate without a rename.
CANONICAL_FEES: dict[str, int] = {
    "group_subscription_monthly": 100,
    "group_subscription_annual": 900,
    "solo_subscription_monthly": 50,
    "solo_subscription_annual": 500,
    "extra_member_fee": 20,
    "event_ad_public": 200,
    "event_ad_county": 500,
    "event_ad_national": 700,
    "nomination_school": 100,
    "nomination_institution": 200,
    "nomination_county": 350,
    "club_election_fee": 200,
    "club_promotion_fee": 250,
    "transfer_ordinary": 20,
    "transfer_elected": 90,
    "group_to_solo_exit": 70,
    "group_leader_vacancy": 70,
    "jitsi_hosting_30min": 0,
    "ai_pass_student_daily": 20,
    "ai_pass_mentor_daily": 100,
    "ai_pass_mentor_monthly": 1400,
}


class PricingError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def canonical_fee_name(fee_name: str) -> str:
    """Map a legacy transaction-type code onto its canonical fee name."""
    return _TXN_ALIASES.get(fee_name, fee_name)


def _code_default(fee_name: str) -> int | float | None:
    """The bootstrap amount for a fee, whichever spelling the caller used."""
    if fee_name in CANONICAL_FEES:
        return CANONICAL_FEES[fee_name]
    if fee_name in FEE_AMOUNTS:
        return FEE_AMOUNTS[fee_name]
    legacy = _FEE_TO_TXN.get(fee_name)
    return FEE_AMOUNTS.get(legacy) if legacy else None


def _is_super_admin(db: Session, user_id: str) -> bool:
    roles, _ = resolve_user_permissions(db, user_id)
    return "super_admin" in set(roles or [])


def _assert_super_admin(db: Session, user_id: str) -> None:
    if not _is_super_admin(db, user_id):
        raise PricingError("Super Administrator access required.", 403)


# ============================================================================
# Reads
# ============================================================================

def get_fee(
    db: Session, fee_name: str, *, environment: str = "production",
    at: datetime | None = None, scope_id: str | None = None,
) -> dict:
    """
    Return the active amount for a fee. Falls back to the code default
    only when no schedule row exists yet, so first-boot behaviour is
    unchanged.
    """
    fee_name = canonical_fee_name(fee_name)
    at = at or _now()
    q = (
        db.query(FeeSchedule)
        .filter(
            FeeSchedule.fee_name == fee_name,
            FeeSchedule.environment == environment,
            FeeSchedule.deleted_at.is_(None),
            FeeSchedule.status.in_(("active", "scheduled")),
            FeeSchedule.effective_from <= at,
        )
    )
    if scope_id:
        scoped = q.filter(FeeSchedule.scope_id == scope_id).order_by(
            FeeSchedule.effective_from.desc()).first()
        if scoped:
            return _view(scoped, source="scoped_schedule")

    row = (
        q.order_by(FeeSchedule.effective_from.desc())
        .first()
    )
    if row and (row.effective_to is None or row.effective_to > at):
        return _view(row, source="schedule")

    # Fall back to the code default.
    default = _code_default(fee_name)
    return {
        "fee_name": fee_name,
        "amount": default or 0,
        "currency": "KES",
        "environment": environment,
        "source": "code_default" if default is not None else "unknown",
        "effective_from": None,
        "fee_schedule_id": None,
    }


def _view(row: FeeSchedule, *, source: str) -> dict:
    return {
        "fee_name": row.fee_name,
        "amount": float(row.amount),
        "currency": row.currency,
        "environment": row.environment,
        "source": source,
        "effective_from": row.effective_from,
        "effective_to": row.effective_to,
        "fee_schedule_id": row.id,
        "version": row.version,
    }


def amount(db: Session, fee_name: str, *, environment: str = "production",
           at: datetime | None = None) -> float:
    return float(get_fee(db, fee_name, environment=environment, at=at)["amount"])


def amount_for_transaction(
    db: Session, txn_type: str, *, environment: str = "production",
) -> float:
    """
    Resolve a legacy transaction-type code to its canonical fee name and
    return the active amount. This is what lets `fee_service` charge the
    scheduled price instead of a hard-coded constant.
    """
    return amount(db, canonical_fee_name(txn_type), environment=environment)


def list_schedules(
    db: Session, *, fee_name: str | None = None, environment: str | None = None,
    include_deleted: bool = False, limit: int = 200,
) -> list[FeeSchedule]:
    q = db.query(FeeSchedule)
    if fee_name:
        q = q.filter(FeeSchedule.fee_name == fee_name)
    if environment:
        q = q.filter(FeeSchedule.environment == environment)
    if not include_deleted:
        q = q.filter(FeeSchedule.deleted_at.is_(None))
    return q.order_by(FeeSchedule.fee_name, FeeSchedule.effective_from.desc()).limit(limit).all()


def history(db: Session, *, fee_name: str, environment: str = "production") -> list[dict]:
    rows = (
        db.query(FeeSchedule)
        .filter(FeeSchedule.fee_name == fee_name, FeeSchedule.environment == environment)
        .order_by(FeeSchedule.effective_from.desc())
        .all()
    )
    return [
        {
            "id": r.id, "version": r.version, "amount": float(r.amount),
            "currency": r.currency, "status": r.status,
            "effective_from": r.effective_from, "effective_to": r.effective_to,
            "reason": r.reason, "created_by": r.created_by,
            "deleted_at": r.deleted_at, "delete_reason": r.delete_reason,
        }
        for r in rows
    ]


# ============================================================================
# Writes (Super Admin only)
# ============================================================================

def set_fee(
    db: Session, *, actor_id: str, fee_name: str, amount: float,
    environment: str = "production", effective_from: datetime | None = None,
    reason: str | None = None, currency: str = "KES",
    scope_type: str | None = None, scope_id: str | None = None,
    replace_from_now: bool = True,
) -> FeeSchedule:
    _assert_super_admin(db, actor_id)
    fee_name = canonical_fee_name(fee_name)
    if environment not in ENVIRONMENTS:
        raise PricingError(f"Unknown environment '{environment}'.", 400)
    if amount < 0:
        raise PricingError("Amount cannot be negative.", 400)
    if not reason or len(reason.strip()) < 5:
        raise PricingError(
            "A reason is required for every pricing change (auditability).", 400)

    effective = effective_from or _now()

    # Reject overlapping active versions for the same fee and environment.
    overlap = (
        db.query(FeeSchedule)
        .filter(
            FeeSchedule.fee_name == fee_name,
            FeeSchedule.environment == environment,
            FeeSchedule.deleted_at.is_(None),
            FeeSchedule.status.in_(("active", "scheduled")),
            FeeSchedule.effective_from <= effective,
        )
        .all()
    )
    open_rows = [r for r in overlap if r.effective_to is None or r.effective_to > effective]

    version = 1
    if open_rows:
        differing_scope = [r for r in open_rows
                           if (r.scope_id or None) != (scope_id or None)]
        if replace_from_now:
            for row in open_rows:
                row.effective_to = effective
                row.status = "expired"
            version = max(r.version for r in open_rows) + 1
        elif differing_scope:
            raise PricingError(
                "An overlapping active fee version exists for this fee and "
                "environment. Notify the Super Administrator and correct it.", 409)
        else:
            raise PricingError(
                "An overlapping active fee version already exists for this fee "
                "and environment.", 409)

    if effective > _now():
        version = version if open_rows else 1
        row = FeeSchedule(
            fee_name=fee_name, amount=amount, currency=currency,
            environment=environment, version=version, effective_from=effective,
            status="scheduled", reason=reason, scope_type=scope_type,
            scope_id=scope_id, created_by=actor_id, approved_by=actor_id,
            last_reviewed_at=_now(),
            next_review_at=_now() + timedelta(days=CONFIG_REVIEW_DAYS),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        _audit(db, actor_id=actor_id, action="fee.scheduled", row=row, reason=reason)
        return row

    row = FeeSchedule(
        fee_name=fee_name, amount=amount, currency=currency,
        environment=environment, version=version, effective_from=effective,
        status="active", reason=reason, scope_type=scope_type, scope_id=scope_id,
        created_by=actor_id, approved_by=actor_id, last_reviewed_at=_now(),
        next_review_at=_now() + timedelta(days=CONFIG_REVIEW_DAYS),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    _audit(db, actor_id=actor_id, action="fee.changed", row=row, reason=reason)
    pnotify.security_notify(
        db, event_key="security.fee_schedule_changed",
        subject=f"Fee schedule changed: {fee_name}",
        body=(f"New amount {currency} {amount} effective "
              f"{effective.date().isoformat()}. Reason: {reason}"),
        severity="critical",
        detail={"fee_name": fee_name, "amount": amount,
                "environment": environment, "fee_schedule_id": row.id},
    )
    return row


def schedule_future_fee(
    db: Session, *, actor_id: str, fee_name: str, amount: float,
    effective_from: datetime, environment: str = "production",
    reason: str | None = None, currency: str = "KES",
) -> FeeSchedule:
    return set_fee(
        db, actor_id=actor_id, fee_name=fee_name, amount=amount,
        environment=environment, effective_from=effective_from, reason=reason,
        currency=currency, replace_from_now=False,
    )


def soft_delete_fee(
    db: Session, *, schedule_id: str, actor_id: str, reason: str,
) -> FeeSchedule:
    _assert_super_admin(db, actor_id)
    row = _require(db, schedule_id)
    row.status = "inactive"
    row.deleted_at = _now()
    row.deleted_by = actor_id
    row.delete_reason = reason
    db.commit()
    db.refresh(row)
    _audit(db, actor_id=actor_id, action="fee.soft_deleted", row=row, reason=reason)
    pnotify.security_notify(
        db, event_key="security.financial_config_change",
        subject=f"Fee schedule deactivated: {row.fee_name}",
        body=reason, severity="critical",
        detail={"fee_schedule_id": row.id},
    )
    return row


def activate_due_schedules(db: Session) -> int:
    """Scheduled changes activate automatically when their date arrives."""
    now = _now()
    rows = (
        db.query(FeeSchedule)
        .filter(
            FeeSchedule.status == "scheduled",
            FeeSchedule.effective_from <= now,
            FeeSchedule.deleted_at.is_(None),
        )
        .all()
    )
    for row in rows:
        # Close anything still open for the same fee/environment.
        for other in (
            db.query(FeeSchedule)
            .filter(
                FeeSchedule.fee_name == row.fee_name,
                FeeSchedule.environment == row.environment,
                FeeSchedule.id != row.id,
                FeeSchedule.status == "active",
                FeeSchedule.deleted_at.is_(None),
            )
            .all()
        ):
            other.status = "expired"
            other.effective_to = now
        row.status = "active"
    if rows:
        db.commit()
    return len(rows)


def review_due_fees(db: Session) -> int:
    """30-day review cycle reminder for fee schedules."""
    now = _now()
    rows = (
        db.query(FeeSchedule)
        .filter(
            FeeSchedule.deleted_at.is_(None),
            FeeSchedule.status == "active",
            FeeSchedule.next_review_at.isnot(None),
            FeeSchedule.next_review_at <= now,
        )
        .all()
    )
    if rows:
        pnotify.security_notify(
            db, event_key="security.config_review_due",
            subject=f"{len(rows)} fee schedule(s) are due for review",
            body="The 30-day financial configuration review cycle has elapsed.",
            severity="warning",
            detail={"count": len(rows)},
        )
    return len(rows)


def mark_reviewed(db: Session, *, schedule_id: str, actor_id: str) -> FeeSchedule:
    _assert_super_admin(db, actor_id)
    row = _require(db, schedule_id)
    row.last_reviewed_at = _now()
    row.next_review_at = _now() + timedelta(days=CONFIG_REVIEW_DAYS)
    db.commit()
    db.refresh(row)
    return row


def verify_amount(
    db: Session, fee_name: str, presented_amount: float,
    *, environment: str = "production",
) -> dict:
    """
    Payment-integrity check. Used before initiating a charge and again
    when a webhook confirms the provider's amount.
    """
    expected = amount(db, fee_name, environment=environment)
    matches = abs(expected - float(presented_amount)) < 0.01
    if not matches:
        pnotify.security_notify(
            db, event_key="security.amount_mismatch",
            subject=f"Payment amount mismatch for {fee_name}",
            body=f"Expected {expected}, received {presented_amount}.",
            severity="critical",
            detail={"fee_name": fee_name, "expected": expected,
                    "presented": presented_amount},
        )
    return {"matches": matches, "expected": expected, "presented": presented_amount}


# ============================================================================
# Helpers
# ============================================================================

def _require(db: Session, schedule_id: str) -> FeeSchedule:
    row = db.query(FeeSchedule).filter(FeeSchedule.id == schedule_id).first()
    if not row:
        raise PricingError("Fee schedule not found.", 404)
    return row


def _audit(db: Session, *, actor_id: str, action: str, row: FeeSchedule,
           reason: str) -> None:
    from app.services.admin_audit_service import log_admin_action

    log_admin_action(
        db, actor_id=actor_id, action=action, target_type="fee_schedule",
        target_id=row.id, new_value=f"{row.currency} {row.amount}", reason=reason,
    )
