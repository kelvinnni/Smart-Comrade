"""
Eligibility service — per-event eligibility rules.

Scope is the coarse filter. Eligibility rules are the fine one: beyond
who *may* see an event, an organiser may declare who is *eligible*.

Rule types:
  institution, county, course, unit, group, academic_year, semester,
  user_type

Semantics:
  - `is_required=True`  every required rule must match (AND).
  - `is_required=False` when any optional rule exists, at least one
                        must match (OR).
A user with no matching required rule is not eligible.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.event_governance import (
    EventEligibilityRule,
    VALID_ELIGIBILITY_RULE_TYPES,
)


logger = logging.getLogger(__name__)


class EventEligibilityError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# ============================================================================
# Context resolution
# ============================================================================

def get_user_context(db: Session, user_id: str) -> dict:
    """
    Build the fact set eligibility rules are evaluated against.
    """
    from app.models.academic import (
        County, Course, Institution, StudentEnrollment, Unit, UnitMembership,
    )
    from app.models.group import GroupMembership
    from app.models.user import User

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return {}

    institution_ids: set[str] = set()
    county_ids: set[str] = set()
    region_ids: set[str] = set()
    course_ids: set[str] = set()
    unit_ids: set[str] = set()
    group_ids: set[str] = set()
    academic_year_ids: set[str] = set()
    semester_ids: set[str] = set()

    if user.institution_id:
        institution_ids.add(user.institution_id)

    enrolments = (
        db.query(StudentEnrollment)
        .filter(
            StudentEnrollment.user_id == user_id,
            StudentEnrollment.status == "active",
        )
        .all()
    )
    for e in enrolments:
        if e.institution_id:
            institution_ids.add(e.institution_id)
        if e.course_id:
            course_ids.add(e.course_id)
        if e.academic_year_id:
            academic_year_ids.add(e.academic_year_id)
        if e.semester_id:
            semester_ids.add(e.semester_id)

    memberships = (
        db.query(UnitMembership)
        .filter(
            UnitMembership.user_id == user_id,
            UnitMembership.status == "active",
        )
        .all()
    )
    for m in memberships:
        if m.unit_id:
            unit_ids.add(m.unit_id)
        if getattr(m, "semester_id", None):
            semester_ids.add(m.semester_id)

    # Unit → course resolution for units joined without an enrolment
    if unit_ids:
        for (course_id,) in (
            db.query(Unit.course_id).filter(Unit.id.in_(unit_ids)).all()
        ):
            if course_id:
                course_ids.add(course_id)

    for (gid,) in (
        db.query(GroupMembership.group_id)
        .filter(
            GroupMembership.user_id == user_id,
            GroupMembership.status.in_(("active", "pending", "provisional_pending")),
        )
        .all()
    ):
        group_ids.add(gid)

    if institution_ids:
        # Region is reached through the county: Institution -> County ->
        # Region. Institution has no region_id of its own.
        rows = (
            db.query(Institution.county_id, County.region_id)
            .join(County, Institution.county_id == County.id)
            .filter(Institution.id.in_(institution_ids))
            .all()
        )
        for county_id, region_id in rows:
            if county_id:
                county_ids.add(county_id)
            if region_id:
                region_ids.add(region_id)

    return {
        "user_id": user_id,
        "user_type": user.user_type,
        "institution_ids": institution_ids,
        "county_ids": county_ids,
        "region_ids": region_ids,
        "course_ids": course_ids,
        "unit_ids": unit_ids,
        "group_ids": group_ids,
        "academic_year_ids": academic_year_ids,
        "semester_ids": semester_ids,
    }


def _rule_matches(rule: EventEligibilityRule, ctx: dict) -> bool:
    rt = rule.rule_type
    if rt == "user_type":
        return (rule.rule_value or "").lower() == (ctx.get("user_type") or "").lower()
    ref = rule.rule_ref_id
    if not ref:
        return False
    bucket = {
        "institution": "institution_ids",
        "county": "county_ids",
        "region": "region_ids",
        "course": "course_ids",
        "unit": "unit_ids",
        "group": "group_ids",
        "academic_year": "academic_year_ids",
        "semester": "semester_ids",
    }.get(rt)
    if not bucket:
        return False
    return ref in ctx.get(bucket, set())


# ============================================================================
# CRUD
# ============================================================================

def add_rule(
    db: Session, *,
    event_id: str,
    rule_type: str,
    rule_ref_id: str | None = None,
    rule_value: str | None = None,
    is_required: bool = True,
    description: str | None = None,
) -> EventEligibilityRule:
    if rule_type not in VALID_ELIGIBILITY_RULE_TYPES:
        raise EventEligibilityError(
            f"Unknown rule_type '{rule_type}'.", 400,
        )
    if rule_type != "user_type" and not rule_ref_id:
        raise EventEligibilityError(
            f"rule_ref_id is required for rule_type '{rule_type}'.", 400,
        )
    if rule_type == "user_type" and not rule_value:
        raise EventEligibilityError(
            "rule_value is required for a user_type rule.", 400,
        )
    rule = EventEligibilityRule(
        event_id=event_id,
        rule_type=rule_type,
        rule_ref_id=rule_ref_id,
        rule_value=rule_value,
        is_required=is_required,
        description=description,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def list_rules(
    db: Session, *, event_id: str,
) -> list[EventEligibilityRule]:
    return (
        db.query(EventEligibilityRule)
        .filter(EventEligibilityRule.event_id == event_id)
        .order_by(EventEligibilityRule.created_at.asc())
        .all()
    )


def delete_rule(db: Session, *, rule_id: str) -> None:
    rule = (
        db.query(EventEligibilityRule)
        .filter(EventEligibilityRule.id == rule_id)
        .first()
    )
    if not rule:
        raise EventEligibilityError("Eligibility rule not found.", 404)
    db.delete(rule)
    db.commit()


# ============================================================================
# Evaluation
# ============================================================================

def evaluate(
    db: Session, *, event: Event | str, user_id: str,
) -> dict:
    """
    Returns {'eligible': bool, 'required_failures': [...],
    'optional_matched': bool, 'rules_evaluated': int}.
    An event with no rules is eligible for everyone in scope.
    """
    event_id = event if isinstance(event, str) else event.id
    rules = list_rules(db, event_id=event_id)
    if not rules:
        return {
            "eligible": True,
            "required_failures": [],
            "optional_matched": True,
            "rules_evaluated": 0,
        }

    ctx = get_user_context(db, user_id)
    if not ctx:
        return {
            "eligible": False,
            "required_failures": ["user_not_found"],
            "optional_matched": False,
            "rules_evaluated": len(rules),
        }

    required = [r for r in rules if r.is_required]
    optional = [r for r in rules if not r.is_required]

    failures = [r.id for r in required if not _rule_matches(r, ctx)]
    eligible = not failures
    optional_matched = True
    if eligible and optional:
        optional_matched = any(_rule_matches(r, ctx) for r in optional)
        eligible = optional_matched

    return {
        "eligible": eligible,
        "required_failures": failures,
        "optional_matched": optional_matched,
        "rules_evaluated": len(rules),
    }


def is_eligible(db: Session, *, event: Event | str, user_id: str) -> bool:
    return evaluate(db, event=event, user_id=user_id)["eligible"]


def filter_eligible(
    db: Session, *, event: Event | str, user_ids: list[str],
) -> list[str]:
    event_id = event if isinstance(event, str) else event.id
    rules = list_rules(db, event_id=event_id)
    if not rules:
        return list(user_ids)

    required = [r for r in rules if r.is_required]
    optional = [r for r in rules if not r.is_required]

    out: list[str] = []
    for uid in user_ids:
        ctx = get_user_context(db, uid)
        if not ctx:
            continue
        if any(not _rule_matches(r, ctx) for r in required):
            continue
        if optional and not any(_rule_matches(r, ctx) for r in optional):
            continue
        out.append(uid)
    return out
