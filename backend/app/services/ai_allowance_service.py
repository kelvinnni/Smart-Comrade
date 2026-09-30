"""
Shared AI allowance service (Module 008 §19.7, Module 010).

Generalised daily/monthly AI pass. Three tiers:

  student_daily   KSh 20    25 requests, expires at local midnight
  mentor_daily    KSh 100   50 requests, expires at local midnight
  mentor_monthly  KSh 1,400 50 requests/day for a month

The Financial module handles the money; this service only checks and
decrements the allowance and records the audit trail. Every AI-triggering
feature must call ``ensure_allowance`` before making the AI call and
``consume`` once it succeeds.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.productivity import AI_PASS_CATALOGUE, AIDailyPass, AIRequestLog
from app.models.user import User


class AIAllowanceError(Exception):
    def __init__(self, message: str, status_code: int = 402):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def catalogue() -> dict[str, dict]:
    return {k: dict(v) for k, v in AI_PASS_CATALOGUE.items()}


def _user(db: Session, user_id: str) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AIAllowanceError("User not found.", 404)
    return user


def _tz(user: User) -> ZoneInfo:
    try:
        return ZoneInfo(user.timezone or "Africa/Nairobi")
    except Exception:
        return ZoneInfo("Africa/Nairobi")


def local_day_bounds(user: User, at: datetime | None = None) -> tuple[datetime, datetime]:
    """Return (local_midnight_today, local_midnight_tomorrow) in UTC."""
    tz = _tz(user)
    at = at or _now()
    local = at.astimezone(tz)
    start_local = local.replace(hour=0, minute=0, second=0, microsecond=0)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def current_pass(
    db: Session, user_id: str, tier: str = "student_daily",
) -> AIDailyPass | None:
    user = _user(db, user_id)
    now = _now()
    return (
        db.query(AIDailyPass)
        .filter(
            AIDailyPass.user_id == user_id,
            AIDailyPass.tier == tier,
            AIDailyPass.status == "active",
            AIDailyPass.expires_at > now,
        )
        .order_by(AIDailyPass.expires_at.desc())
        .first()
    )


def remaining(db: Session, user_id: str, tier: str = "student_daily") -> int:
    p = current_pass(db, user_id, tier)
    if not p:
        return 0
    return max(0, p.requests_allocated - p.requests_used)


def ensure_allowance(
    db: Session, user_id: str, *, tier: str = "student_daily",
) -> AIDailyPass:
    """Raise 402 if the user has no usable AI allowance."""
    p = current_pass(db, user_id, tier)
    if not p:
        raise AIAllowanceError(
            "You do not have an active AI pass. Purchase one to use AI features.",
            402,
        )
    if p.requests_used >= p.requests_allocated:
        raise AIAllowanceError(
            "Your AI allowance is exhausted. Purchase another pass to continue.",
            402,
        )
    return p


def consume(
    db: Session,
    user_id: str,
    *,
    feature: str,
    tier: str = "student_daily",
    source_type: str | None = None,
    source_id: str | None = None,
) -> AIRequestLog:
    """Decrement the allowance by one request and log it."""
    p = ensure_allowance(db, user_id, tier=tier)
    p.requests_used += 1
    if p.requests_used >= p.requests_allocated:
        pass  # remains 'active' but exhausted until expiry; next call rejects

    log = AIRequestLog(
        user_id=user_id, pass_id=p.id, feature=feature,
        source_type=source_type, source_id=source_id, status="consumed",
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    if p.requests_allocated - p.requests_used <= 3:
        _notify_low(db, user_id, p)
    return log


def refund(db: Session, log_id: str, reason: str | None = None) -> AIRequestLog:
    """Return a request to the allowance when the failure was platform-side."""
    log = db.query(AIRequestLog).filter(AIRequestLog.id == log_id).first()
    if not log:
        raise AIAllowanceError("AI request log not found.", 404)
    if log.refunded:
        return log
    p = db.query(AIDailyPass).filter(AIDailyPass.id == log.pass_id).first() if log.pass_id else None
    if p and p.requests_used > 0:
        p.requests_used -= 1
    log.refunded = True
    log.status = "refunded"
    log.failure_reason = reason
    db.commit()
    db.refresh(log)
    return log


def purchase(
    db: Session, user_id: str, *, tier: str = "student_daily",
    transaction_id: str | None = None, auto_renew: bool = False,
) -> AIDailyPass:
    """
    Grant an AI pass. Called after a successful Financial transaction —
    the payment itself is initiated through ``fee_service``.
    """
    if tier not in AI_PASS_CATALOGUE:
        raise AIAllowanceError(f"Unknown AI pass tier '{tier}'.", 400)
    spec = AI_PASS_CATALOGUE[tier]
    user = _user(db, user_id)
    now = _now()

    if spec["period"] == "month":
        expires = now + timedelta(days=30)
    else:
        _, expires = local_day_bounds(user, now)
    local_date = now.astimezone(_tz(user)).date()

    existing = current_pass(db, user_id, tier)
    if existing and existing.expires_at > now:
        existing.requests_allocated += spec["requests"]
        existing.transaction_id = transaction_id or existing.transaction_id
        db.commit()
        db.refresh(existing)
        return existing

    row = AIDailyPass(
        user_id=user_id, tier=tier, requests_allocated=spec["requests"],
        requests_used=0, amount=spec["amount"], currency=spec["currency"],
        local_date=local_date, purchased_at=now, expires_at=expires,
        status="active", transaction_id=transaction_id, auto_renew=auto_renew,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    from app.services.notification_service import notify_user

    try:
        notify_user(
            db, user_id=user_id,
            subject="AI pass activated",
            text_body=(
                f"Your {tier.replace('_', ' ')} pass is active: "
                f"{spec['requests']} AI requests."
            ),
            event_key="productivity.ai.pass_purchased",
            source_type="ai_pass", source_id=row.id,
        )
    except Exception:
        pass
    return row


def expire_stale_passes(db: Session) -> int:
    now = _now()
    rows = (
        db.query(AIDailyPass)
        .filter(AIDailyPass.status == "active", AIDailyPass.expires_at <= now)
        .all()
    )
    for row in rows:
        row.status = "expired"
    if rows:
        db.commit()
    return len(rows)


def usage_today(db: Session, user_id: str, tier: str = "student_daily") -> dict:
    p = current_pass(db, user_id, tier)
    if not p:
        return {
            "tier": tier, "active": False, "allocated": 0, "used": 0,
            "remaining": 0, "expires_at": None,
        }
    return {
        "tier": tier,
        "active": True,
        "allocated": p.requests_allocated,
        "used": p.requests_used,
        "remaining": max(0, p.requests_allocated - p.requests_used),
        "expires_at": p.expires_at,
    }


def _notify_low(db: Session, user_id: str, p: AIDailyPass) -> None:
    from app.services.notification_service import notify_user

    try:
        notify_user(
            db, user_id=user_id,
            subject="AI allowance running low",
            text_body=(
                f"{max(0, p.requests_allocated - p.requests_used)} AI requests "
                "remaining today."
            ),
            event_key="productivity.ai.allowance_low",
            source_type="ai_pass", source_id=p.id,
        )
    except Exception:
        pass
