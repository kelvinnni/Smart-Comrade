"""
Module 013 — opportunity posting, opportunity matching, external
moderation, abuse detection and the external-facing rate limits.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.pwa_external import (
    MODERATION_ACTIONS, OPPORTUNITIES_PER_MONTH, OPPORTUNITY_TYPES,
    ExternalAbuseSignal, ExternalModerationAction, ExternalModerationAppeal,
    ExternalOpportunity, ExternalOpportunityMatch, ExternalUser,
)
from app.services import external_notification_service as enotify
from app.services import external_verification_service as verify_svc
from app.services.external_verification_service import ExternalError
from app.services.role_service import resolve_user_permissions


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Opportunity posting
# ============================================================================

def create_opportunity(
    db: Session, *, external_user_id: str, opportunity_type: str, title: str,
    description: str | None = None, organization_name: str | None = None,
    location: str | None = None, is_remote: bool = False,
    eligibility: dict | None = None, requirements: list | None = None,
    benefits: str | None = None, application_url: str | None = None,
    deadline: datetime | None = None, duration: str | None = None,
    terms: str | None = None, institution_id: str | None = None,
) -> ExternalOpportunity:
    if opportunity_type not in OPPORTUNITY_TYPES:
        raise ExternalError(f"Unknown opportunity type '{opportunity_type}'.", 400)
    verify_svc.require_capability(db, external_user_id, "opportunity")
    _assert_opportunity_rate(db, external_user_id)

    row = ExternalOpportunity(
        external_user_id=external_user_id, opportunity_type=opportunity_type,
        title=title, description=description, organization_name=organization_name,
        location=location, is_remote=is_remote, eligibility=eligibility,
        requirements=requirements or [], benefits=benefits,
        application_url=application_url, deadline=deadline, duration=duration,
        terms=terms, institution_id=institution_id, status="submitted",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def _assert_opportunity_rate(db: Session, external_user_id: str) -> None:
    month = (
        db.query(ExternalOpportunity)
        .filter(
            ExternalOpportunity.external_user_id == external_user_id,
            ExternalOpportunity.created_at >= _now() - timedelta(days=30),
        )
        .count()
    )
    if month >= OPPORTUNITIES_PER_MONTH:
        raise ExternalError(
            f"Opportunity posting limit reached ({OPPORTUNITIES_PER_MONTH}/month).", 429)


def review_opportunity(
    db: Session, *, opportunity_id: str, actor_id: str, approve: bool,
    notes: str | None = None,
) -> ExternalOpportunity:
    if not _is_platform_or_institution_admin(db, actor_id):
        raise ExternalError("Platform or institution administration required.", 403)
    row = _require_opportunity(db, opportunity_id)
    if row.status not in ("submitted", "under_review"):
        raise ExternalError(f"This opportunity is '{row.status}'.", 409)

    row.reviewed_by = actor_id
    row.review_notes = notes
    if approve:
        row.status = "published"
        row.published_at = _now()
        _notify_eligible_students(db, row)
        enotify.emit(
            db, external_user_id=row.external_user_id,
            event_key="opportunity.published",
            subject="Your opportunity is published",
            body=row.title, source_id=row.id)
    else:
        row.status = "closed"
        row.closed_reason = notes or "Rejected during review."
        enotify.emit(
            db, external_user_id=row.external_user_id,
            event_key="opportunity.rejected",
            subject="Your opportunity was not published", body=row.closed_reason,
            source_id=row.id)
    db.commit()
    db.refresh(row)
    return row


def _notify_eligible_students(db: Session, row: ExternalOpportunity) -> None:
    from app.models.user import User

    matches = match_opportunity(db, opportunity_id=row.id, limit=300)
    from app.services.notification_service import notify_user

    for match in matches:
        try:
            notify_user(
                db, user_id=match["student_id"],
                subject=f"Opportunity: {row.title}",
                text_body=(f"A {row.opportunity_type.replace('_', ' ')} from "
                           f"{row.organization_name or 'an organisation'} "
                           "may match your profile."),
                event_key="opportunity.published",
                source_type="opportunity", source_id=row.id,
                link_url=f"/opportunities/{row.id}",
            )
        except Exception:
            continue


def close_opportunity(
    db: Session, *, opportunity_id: str, actor_id: str, reason: str | None = None,
) -> ExternalOpportunity:
    row = _require_opportunity(db, opportunity_id)
    external = db.query(ExternalUser).filter(
        ExternalUser.id == row.external_user_id).first()
    if not (external and external.user_id == actor_id) \
            and not _is_platform_or_institution_admin(db, actor_id):
        raise ExternalError("Only the poster or administration may close this.", 403)
    row.status = "closed"
    row.closed_reason = reason
    db.commit()
    db.refresh(row)
    return row


def expire_stale_opportunities(db: Session) -> int:
    now = _now()
    rows = (
        db.query(ExternalOpportunity)
        .filter(
            ExternalOpportunity.status == "published",
            ExternalOpportunity.deadline.isnot(None),
            ExternalOpportunity.deadline <= now,
        )
        .all()
    )
    for row in rows:
        row.status = "expired"
        enotify.emit(
            db, external_user_id=row.external_user_id,
            event_key="opportunity.expired",
            subject="Your opportunity has expired", source_id=row.id)
    if rows:
        db.commit()
    return len(rows)


def browse_opportunities(
    db: Session, *, opportunity_type: str | None = None, location: str | None = None,
    remote_only: bool = False, search: str | None = None, limit: int = 50,
    offset: int = 0,
) -> list[ExternalOpportunity]:
    q = db.query(ExternalOpportunity).filter(ExternalOpportunity.status == "published")
    if opportunity_type:
        q = q.filter(ExternalOpportunity.opportunity_type == opportunity_type)
    if location:
        q = q.filter(ExternalOpportunity.location.ilike(f"%{location}%"))
    if remote_only:
        q = q.filter(ExternalOpportunity.is_remote.is_(True))
    if search:
        like = f"%{search}%"
        q = q.filter(ExternalOpportunity.title.ilike(like))
    rows = q.order_by(ExternalOpportunity.published_at.desc()).limit(limit).offset(offset).all()
    for row in rows:
        row.view_count = (row.view_count or 0) + 1
    db.commit()
    return rows


# ============================================================================
# Opportunity matching — a suggestion, never a selection
# ============================================================================

def match_opportunity(
    db: Session, *, opportunity_id: str, limit: int = 50,
) -> list[dict]:
    opportunity = _require_opportunity(db, opportunity_id)
    eligibility = opportunity.eligibility or {}

    from app.models.user import User

    users = (
        db.query(User)
        .filter(
            User.user_type.in_(("student", "solo_learner")),
            User.account_status == "active",
        )
        .limit(2000)
        .all()
    )

    out: list[dict] = []
    for user in users:
        score = 0.0
        reasons: list[str] = []
        if eligibility.get("institution_id") and getattr(user, "institution_id", None) != \
                eligibility["institution_id"]:
            continue
        if eligibility.get("year_level") and getattr(user, "year_level", None) != \
                eligibility["year_level"]:
            continue
        if opportunity.institution_id and getattr(user, "institution_id", None) == \
                opportunity.institution_id:
            score += 2.0
            reasons.append("Same institution.")
        if eligibility.get("programme") and opportunity.matched_programmes:
            if eligibility["programme"] in opportunity.matched_programmes:
                score += 1.5
                reasons.append("Programme match.")
        for req in opportunity.requirements or []:
            if isinstance(req, str) and req.lower() in (
                (getattr(user, "bio", "") or "").lower()
            ):
                score += 0.5
                reasons.append(f"Profile mentions {req}.")
        if user.user_type == "student":
            score += 0.2
        out.append({
            "student_id": user.id, "match_score": round(score, 2),
            "match_reasons": reasons,
        })

    out.sort(key=lambda r: r["match_score"], reverse=True)
    return out[:limit]


def suggest_for_student(
    db: Session, *, student_id: str, limit: int = 20,
) -> list[dict]:
    published = db.query(ExternalOpportunity).filter(
        ExternalOpportunity.status == "published").limit(200).all()

    from app.models.user import User

    user = db.query(User).filter(User.id == student_id).first()
    out: list[dict] = []
    for opp in published:
        eligibility = opp.eligibility or {}
        if eligibility.get("institution_id") and getattr(user, "institution_id", None) != \
                eligibility["institution_id"]:
            continue
        score = 0.5 if not opp.institution_id or \
            opp.institution_id == getattr(user, "institution_id", None) else 0.0
        out.append({
            "opportunity_id": opp.id, "title": opp.title,
            "type": opp.opportunity_type, "organization": opp.organization_name,
            "deadline": opp.deadline, "score": round(score, 2),
        })
    out.sort(key=lambda r: r["score"], reverse=True)
    return out[:limit]


def record_match(
    db: Session, *, opportunity_id: str, student_id: str, score: float,
    reasons: list | None = None,
) -> ExternalOpportunityMatch:
    existing = (
        db.query(ExternalOpportunityMatch)
        .filter(
            ExternalOpportunityMatch.opportunity_id == opportunity_id,
            ExternalOpportunityMatch.student_id == student_id,
        )
        .first()
    )
    if existing:
        return existing
    row = ExternalOpportunityMatch(
        opportunity_id=opportunity_id, student_id=student_id,
        match_score=score, match_reasons=reasons or [], status="suggested",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def share_with_poster(
    db: Session, *, match_id: str, student_id: str,
) -> ExternalOpportunityMatch:
    """The student must consent before their profile reaches the poster."""
    row = db.query(ExternalOpportunityMatch).filter(
        ExternalOpportunityMatch.id == match_id).first()
    if not row:
        raise ExternalError("Match not found.", 404)
    if row.student_id != student_id:
        raise ExternalError("This match belongs to another student.", 403)
    row.shared_with_poster = True
    row.shared_at = _now()
    row.status = "shared"
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Moderation
# ============================================================================

def apply_moderation(
    db: Session, *, external_user_id: str, actor_id: str, action_type: str,
    reason: str, trigger: str | None = None, related_type: str | None = None,
    related_id: str | None = None, expires_at: datetime | None = None,
) -> ExternalModerationAction:
    if action_type not in MODERATION_ACTIONS:
        raise ExternalError(f"Unknown moderation action '{action_type}'.", 400)
    if not _is_platform_or_institution_admin(db, actor_id):
        raise ExternalError("Platform administration required.", 403)

    row = ExternalModerationAction(
        external_user_id=external_user_id, action_type=action_type, trigger=trigger,
        reason=reason, related_type=related_type, related_id=related_id,
        issued_by=actor_id, status="active", expires_at=expires_at,
    )
    db.add(row)

    external = db.query(ExternalUser).filter(ExternalUser.id == external_user_id).first()
    if external:
        if action_type == "suspension":
            external.verification_status = "suspended"
            external.suspended_reason = reason
        elif action_type == "revocation":
            external.verification_status = "revoked"
            external.revoked_reason = reason
    db.commit()
    db.refresh(row)

    enotify.emit(
        db, external_user_id=external_user_id, event_key="moderation.action",
        subject=f"Moderation action: {action_type.replace('_', ' ')}",
        body=reason, force=True, source_id=row.id)
    return row


def appeal_moderation(
    db: Session, *, action_id: str, external_user_id: str, reason: str,
) -> ExternalModerationAppeal:
    action = db.query(ExternalModerationAction).filter(
        ExternalModerationAction.id == action_id).first()
    if not action:
        raise ExternalError("Moderation action not found.", 404)
    if action.external_user_id != external_user_id:
        raise ExternalError("This action belongs to another user.", 403)

    row = ExternalModerationAppeal(
        moderation_action_id=action_id, external_user_id=external_user_id,
        reason=reason, status="submitted",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def decide_moderation_appeal(
    db: Session, *, appeal_id: str, actor_id: str, outcome: str,
    notes: str | None = None,
) -> ExternalModerationAppeal:
    if not _is_platform_or_institution_admin(db, actor_id):
        raise ExternalError("Platform administration required.", 403)
    if outcome not in ("upheld", "overturned", "modified"):
        raise ExternalError("Outcome must be upheld|overturned|modified.", 400)

    appeal = db.query(ExternalModerationAppeal).filter(
        ExternalModerationAppeal.id == appeal_id).first()
    if not appeal:
        raise ExternalError("Appeal not found.", 404)

    appeal.outcome = outcome
    appeal.decision_notes = notes
    appeal.status = "decided"
    appeal.reviewer_id = actor_id
    appeal.decided_at = _now()

    action = db.query(ExternalModerationAction).filter(
        ExternalModerationAction.id == appeal.moderation_action_id).first()
    if action and outcome in ("overturned", "modified"):
        action.status = "reversed"
        action.reversed_at = _now()
        external = db.query(ExternalUser).filter(
            ExternalUser.id == action.external_user_id).first()
        if external and external.verification_status == "suspended":
            external.verification_status = "approved"
            external.suspended_reason = None
    db.commit()
    db.refresh(appeal)
    return appeal


def moderation_queue(
    db: Session, *, status: str | None = "open", limit: int = 100,
) -> list[ExternalModerationAction]:
    q = db.query(ExternalModerationAction)
    if status:
        q = q.filter(ExternalModerationAction.status == status)
    return q.order_by(ExternalModerationAction.created_at.desc()).limit(limit).all()


# ============================================================================
# Abuse detection and response
# ============================================================================

ABUSE_SIGNAL_SEVERITY = {
    "multiple_accounts_same_device": "high",
    "multiple_accounts_same_ip": "high",
    "repeated_declined_requests": "medium",
    "repeated_reports": "medium",
    "suspicious_verification_pattern": "high",
    "relay_bypass_attempt": "critical",
    "internal_data_probe": "critical",
    "sandbox_credential_in_production": "critical",
}


def record_abuse_signal(
    db: Session, *, signal_type: str, external_user_id: str | None = None,
    source_ip: str | None = None, device_fingerprint: str | None = None,
    detail: dict | None = None,
) -> ExternalAbuseSignal:
    severity = ABUSE_SIGNAL_SEVERITY.get(signal_type, "low")
    row = ExternalAbuseSignal(
        external_user_id=external_user_id, signal_type=signal_type, detail=detail,
        source_ip=source_ip, device_fingerprint=device_fingerprint,
        severity=severity, status="open",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    if severity in ("high", "critical"):
        from app.services.notification_service import users_with_roles

        watchers = users_with_roles(db, ("super_admin", "platform_admin"))
        enotify.notify_users(
            db, user_ids=watchers, event_key="external.abuse_signal",
            subject=f"Abuse signal: {signal_type.replace('_', ' ')}",
            body=f"Severity: {severity}. External user: {external_user_id or 'unknown'}.",
            force=True, source_type="abuse_signal", source_id=row.id)
    return row


def respond_to_signal(
    db: Session, *, signal_id: str, actor_id: str, action: str,
    notes: str | None = None, issue_moderation: bool = True,
) -> dict:
    if not _is_platform_or_institution_admin(db, actor_id):
        raise ExternalError("Platform administration required.", 403)
    signal = db.query(ExternalAbuseSignal).filter(
        ExternalAbuseSignal.id == signal_id).first()
    if not signal:
        raise ExternalError("Abuse signal not found.", 404)

    mapping = {
        "warning": "warning",
        "rate_limit": "rate_limit_reduction",
        "restrict": "rate_limit_reduction",
        "suspend": "suspension",
        "revoke": "revocation",
    }
    signal.action_taken = action
    signal.status = "actioned"
    signal.resolved_at = _now()
    signal.detail = {**(signal.detail or {}), "resolution_notes": notes}

    result: dict = {"signal_id": signal.id, "action_taken": action}
    if issue_moderation and signal.external_user_id and action in mapping:
        moderation = apply_moderation(
            db, external_user_id=signal.external_user_id, actor_id=actor_id,
            action_type=mapping[action], reason=notes or f"Abuse response: {action}",
            trigger=signal.signal_type, related_type="abuse_signal",
            related_id=signal.id,
        )
        result["moderation_action_id"] = moderation.id
    else:
        db.commit()
    return result


def check_multi_account(db: Session, *, external_user_id: str,
                        source_ip: str | None = None,
                        device_fingerprint: str | None = None) -> list[dict]:
    """Multiple accounts from the same device or IP (§11.6)."""
    signals: list[dict] = []
    if source_ip:
        same_ip = db.query(ExternalAbuseSignal).filter(
            ExternalAbuseSignal.source_ip == source_ip,
            ExternalAbuseSignal.external_user_id.isnot(None),
            ExternalAbuseSignal.external_user_id != external_user_id,
        ).count()
        if same_ip:
            signals.append({"signal_type": "multiple_accounts_same_ip",
                            "count": same_ip})
    if device_fingerprint:
        same_device = db.query(ExternalAbuseSignal).filter(
            ExternalAbuseSignal.device_fingerprint == device_fingerprint,
            ExternalAbuseSignal.external_user_id.isnot(None),
            ExternalAbuseSignal.external_user_id != external_user_id,
        ).count()
        if same_device:
            signals.append({"signal_type": "multiple_accounts_same_device",
                            "count": same_device})
    return signals


# ============================================================================
# Helpers
# ============================================================================

def _require_opportunity(db: Session, opportunity_id: str) -> ExternalOpportunity:
    row = db.query(ExternalOpportunity).filter(
        ExternalOpportunity.id == opportunity_id).first()
    if not row:
        raise ExternalError("Opportunity not found.", 404)
    return row


def _is_platform_or_institution_admin(db: Session, user_id: str) -> bool:
    roles, _ = resolve_user_permissions(db, user_id)
    return bool({"super_admin", "platform_admin", "institution_admin", "compliance_officer"}
                & set(roles or []))
