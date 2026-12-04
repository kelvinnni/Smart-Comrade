"""Institution subscription service.

Resolves whether a student is covered by an institution-wide grant, and manages
the grant lifecycle. The Super Administrator is the only role allowed to grant
or revoke; that check lives in the API layer so the service stays reusable by
scripts and tests.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.academic import Institution, StudentEnrollment
from app.models.institution_subscription import (
    INSTITUTION_SUB_ACTIVE,
    INSTITUTION_SUB_EXPIRED,
    INSTITUTION_SUB_EXPIRING,
    INSTITUTION_SUB_EXPIRING_DAYS,
    INSTITUTION_SUB_GRACE,
    INSTITUTION_SUB_GRACE_DAYS,
    INSTITUTION_SUB_REVOKED,
    InstitutionSubscription,
)
from app.services.admin_audit_service import log_admin_action

logger = logging.getLogger(__name__)


class InstitutionSubscriptionError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    """Normalise a DB timestamp to an aware UTC datetime."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _to_datetime(value: date | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return _as_utc(value)
    return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)


# ─────────────────────────────────────────────────────────────────────────
# Queries
# ─────────────────────────────────────────────────────────────────────────

def get_latest_subscription(
    db: Session, institution_id: str,
) -> InstitutionSubscription | None:
    return (
        db.query(InstitutionSubscription)
        .filter(InstitutionSubscription.institution_id == institution_id)
        .order_by(InstitutionSubscription.created_at.desc())
        .first()
    )


def list_subscriptions(
    db: Session, institution_id: str,
) -> list[InstitutionSubscription]:
    return (
        db.query(InstitutionSubscription)
        .filter(InstitutionSubscription.institution_id == institution_id)
        .order_by(InstitutionSubscription.created_at.desc())
        .all()
    )


def active_student_count(db: Session, institution_id: str) -> int:
    return (
        db.query(StudentEnrollment)
        .filter(
            StudentEnrollment.institution_id == institution_id,
            StudentEnrollment.status == "active",
        )
        .count()
    )


def effective_status(
    sub: InstitutionSubscription, now: datetime | None = None,
) -> str:
    """Reduce a grant row to its effective state at ``now``."""
    now = now or _now()
    if sub.status == INSTITUTION_SUB_REVOKED:
        return INSTITUTION_SUB_REVOKED

    end = _as_utc(sub.period_end)
    if end > now:
        if (end - now) <= timedelta(days=INSTITUTION_SUB_EXPIRING_DAYS):
            return INSTITUTION_SUB_EXPIRING
        return INSTITUTION_SUB_ACTIVE

    if end + timedelta(days=INSTITUTION_SUB_GRACE_DAYS) > now:
        return INSTITUTION_SUB_GRACE

    return INSTITUTION_SUB_EXPIRED


def institution_entitlement(
    db: Session, institution_id: str,
) -> dict:
    """Resolve a grant into an entitlement decision for an institution."""
    sub = get_latest_subscription(db, institution_id)
    if sub is None:
        return {
            "has_entitlement": False,
            "institution_id": institution_id,
            "status": "none",
            "source": None,
            "period_end": None,
            "seats": None,
            "active_student_count": None,
            "reason": "No institution subscription.",
        }

    status = effective_status(sub)
    enrolled = active_student_count(db, institution_id)
    base = {
        "institution_id": institution_id,
        "status": status,
        "source": "institution",
        "period_end": sub.period_end,
        "seats": sub.seats,
        "active_student_count": enrolled,
    }

    if status in (INSTITUTION_SUB_REVOKED, INSTITUTION_SUB_EXPIRED):
        return {
            **base,
            "has_entitlement": False,
            "reason": (
                "Institution subscription was revoked."
                if status == INSTITUTION_SUB_REVOKED
                else "Institution subscription expired."
            ),
        }

    if sub.seats is not None and enrolled > sub.seats:
        return {
            **base,
            "has_entitlement": False,
            "reason": (
                f"Institution subscription covers {sub.seats} students; "
                f"{enrolled} are enrolled."
            ),
        }

    return {**base, "has_entitlement": True, "reason": None}


def student_institution_id(db: Session, user_id: str) -> str | None:
    """Institution of the student's most recent active enrollment."""
    row = (
        db.query(StudentEnrollment)
        .filter(
            StudentEnrollment.user_id == user_id,
            StudentEnrollment.status == "active",
        )
        .order_by(StudentEnrollment.created_at.desc())
        .first()
    )
    return row.institution_id if row else None


def student_entitlement(db: Session, user_id: str) -> dict:
    """Entitlement view for a student's account."""
    institution_id = student_institution_id(db, user_id)
    if not institution_id:
        return {
            "has_entitlement": False,
            "institution_id": None,
            "institution_name": None,
            "status": "none",
            "source": None,
            "period_end": None,
            "seats": None,
            "active_student_count": None,
            "reason": "No active academic enrollment.",
        }

    institution = db.get(Institution, institution_id)
    result = institution_entitlement(db, institution_id)
    return {
        **result,
        "institution_name": institution.name if institution else None,
    }


# ─────────────────────────────────────────────────────────────────────────
# Grant lifecycle
# ─────────────────────────────────────────────────────────────────────────

def grant_subscription(
    db: Session,
    *,
    institution_id: str,
    granted_by: str,
    plan_type: str = "yearly",
    period_start: date | datetime | None = None,
    period_end: date | datetime | None = None,
    seats: int | None = None,
    reference: str | None = None,
    notes: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> InstitutionSubscription:
    institution = db.get(Institution, institution_id)
    if not institution:
        raise InstitutionSubscriptionError("Institution not found.", 404)

    now = _now()
    start = _to_datetime(period_start) or now
    if period_end is None:
        days = 365 if plan_type in ("yearly", "custom") else 30
        end = start + timedelta(days=days)
    else:
        end = _to_datetime(period_end)

    if end <= start:
        raise InstitutionSubscriptionError(
            "period_end must be after period_start.", 422,
        )
    if seats is not None and seats < 0:
        raise InstitutionSubscriptionError("seats cannot be negative.", 422)

    # One active grant per institution: supersede previous live grants while
    # keeping them in history.
    for previous in (
        db.query(InstitutionSubscription)
        .filter(
            InstitutionSubscription.institution_id == institution_id,
            InstitutionSubscription.status.in_(
                ["active", "expiring", "grace"]
            ),
        )
        .all()
    ):
        previous.status = INSTITUTION_SUB_REVOKED
        previous.revoked_by = granted_by
        previous.revoked_at = now
        previous.revoke_reason = "Superseded by a newer institution grant."

    subscription = InstitutionSubscription(
        institution_id=institution_id,
        plan_type=plan_type,
        status=INSTITUTION_SUB_ACTIVE,
        seats=seats,
        period_start=start,
        period_end=end,
        granted_by=granted_by,
        granted_at=now,
        reference=reference,
        notes=notes,
    )
    db.add(subscription)
    db.flush()

    log_admin_action(
        db,
        actor_id=granted_by,
        action="institution.subscription.grant",
        target_type="institution",
        target_id=institution_id,
        new_value=(
            f"plan={plan_type} seats={seats} "
            f"period={start.isoformat()}..{end.isoformat()}"
        ),
        reason=notes,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    db.refresh(subscription)
    logger.info(
        "Institution subscription granted institution=%s plan=%s end=%s",
        institution_id, plan_type, end,
    )
    return subscription


def revoke_subscription(
    db: Session,
    *,
    institution_id: str,
    revoked_by: str,
    reason: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> InstitutionSubscription:
    subscription = get_latest_subscription(db, institution_id)
    if subscription is None:
        raise InstitutionSubscriptionError(
            "Institution has no subscription to revoke.", 404,
        )
    if subscription.status == INSTITUTION_SUB_REVOKED:
        raise InstitutionSubscriptionError(
            "Institution subscription is already revoked.", 409,
        )

    now = _now()
    previous_status = subscription.status
    subscription.status = INSTITUTION_SUB_REVOKED
    subscription.revoked_by = revoked_by
    subscription.revoked_at = now
    subscription.revoke_reason = reason

    log_admin_action(
        db,
        actor_id=revoked_by,
        action="institution.subscription.revoke",
        target_type="institution",
        target_id=institution_id,
        old_value=previous_status,
        new_value=INSTITUTION_SUB_REVOKED,
        reason=reason,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    db.refresh(subscription)
    return subscription
