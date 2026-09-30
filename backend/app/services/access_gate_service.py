"""
Generic subscription access gate.

``subscription_gate_service`` is assessment-scoped. Projects (006),
Productivity (010) and Mentorship (008) all need the same question
answered for a bare student id: is this student entitled to write right
now, and if not, is it read-only or a hard block?

States:
  full_access  — trial, active subscription
  read_only    — within the lapse grace window
  blocked      — grace elapsed; data preserved, writes refused
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.financial import Subscription
from app.models.group import GroupMembership


class AccessGateError(Exception):
    def __init__(self, message: str, status_code: int = 403):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _state_for(sub: Subscription, now: datetime) -> tuple[str, str | None]:
    """Return (state, reason) for one subscription row."""
    if sub.status == "trial" and (sub.period_end is None or sub.period_end > now):
        return "full_access", None
    if sub.status == "active":
        if sub.period_end is None or sub.period_end > now:
            return "full_access", None
    # Lapsed — check the grace window.
    if sub.period_end is not None:
        grace_end = sub.period_end
        grace_days = getattr(sub, "grace_days", None)
        if grace_days:
            from datetime import timedelta
            grace_end = sub.period_end + timedelta(days=grace_days)
        if grace_end > now:
            return "read_only", "Your subscription has lapsed; access is read-only during grace."
    return "blocked", "Your subscription has expired. Renew to regain write access."


_RANK = {"full_access": 3, "read_only": 2, "blocked": 1, "none": 0}


def resolve_student_state(db: Session, student_id: str) -> dict:
    """
    Best (most favourable) subscription state across solo and group
    subscriptions. ``state`` is one of full_access | read_only | blocked |
    none. ``none`` means no subscription record exists at all.
    """
    now = _now()
    states: list[tuple[str, str | None]] = []

    solo = (
        db.query(Subscription)
        .filter(
            Subscription.subscriber_type == "solo",
            Subscription.user_id == student_id,
        )
        .order_by(Subscription.period_end.desc())
        .first()
    )
    if solo:
        states.append(_state_for(solo, now))

    group_ids = [
        r[0] for r in db.query(GroupMembership.group_id).filter(
            GroupMembership.user_id == student_id,
            GroupMembership.status == "active",
        ).all()
    ]
    if group_ids:
        for gs in (
            db.query(Subscription)
            .filter(
                Subscription.subscriber_type == "group",
                Subscription.group_id.in_(group_ids),
            )
            .all()
        ):
            states.append(_state_for(gs, now))

    if not states:
        return {"state": "none", "reason": None,
                "full_access": False, "read_only": False, "blocked": True}

    best = max(states, key=lambda s: _RANK[s[0]])
    return {
        "state": best[0],
        "reason": best[1],
        "full_access": best[0] == "full_access",
        "read_only": best[0] == "read_only",
        "blocked": best[0] == "blocked",
    }


def can_write(db: Session, student_id: str) -> bool:
    return resolve_student_state(db, student_id)["full_access"]


def ensure_can_write(
    db: Session, student_id: str, *, surface: str = "this feature",
) -> None:
    """Raise 403 unless the student currently has full (write) access."""
    state = resolve_student_state(db, student_id)
    if state["blocked"]:
        raise AccessGateError(
            state["reason"] or f"An active subscription is required for {surface}.",
            status_code=403,
        )
    if not state["full_access"]:
        raise AccessGateError(
            f"You have read-only access. An active subscription is required "
            f"to make changes in {surface}.",
            status_code=403,
        )
