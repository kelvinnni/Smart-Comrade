"""
Module 013 — engagement requests, relationships, the Relay Service and
the consent chain.

The Relay Service is the mediator between external users and internal
student systems. It enforces verification, relationship existence, scope,
recipient permission, rate limits and consent on *every* interaction, and
logs each one. It never interprets message content and never lets an
external user reach internal data directly.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.project import Project, ProjectMember
from app.models.project_innovation import PitchCard
from app.models.pwa_external import (
    CONSECUTIVE_DECLINE_COOLING_DAYS, DECLINE_COOLDOWN_DAYS,
    MAX_PENDING_REQUESTS, MAX_REQUESTS_PER_MONTH, MAX_REQUESTS_PER_WEEK,
    MESSAGES_PER_RELATIONSHIP_PER_DAY, REQUEST_EXPIRY_DAYS,
    RELATIONSHIP_TYPES, ExternalConsentRecord, ExternalEngagementRequest,
    ExternalRelationship, ExternalUser, RelayAuditLog, RelayMessage,
)
from app.services import external_notification_service as enotify
from app.services import external_verification_service as verify_svc
from app.services.external_verification_service import ExternalError
from app.services.role_service import resolve_user_permissions


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Engagement requests
# ============================================================================

def create_request(
    db: Session, *, external_user_id: str, project_id: str,
    request_type: str, pitch_card_id: str | None = None, **fields,
) -> ExternalEngagementRequest:
    if request_type not in ("contributor", "sponsor"):
        raise ExternalError("request_type must be contributor|sponsor.", 400)
    capability = "contributor_request" if request_type == "contributor" else "sponsor_request"
    verify_svc.require_capability(db, external_user_id, capability)

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project or not project.is_external_visible:
        raise ExternalError("That project is not open for external engagement.", 404)

    _assert_request_limits(db, external_user_id=external_user_id, project_id=project_id)

    card = None
    if pitch_card_id:
        card = db.query(PitchCard).filter(PitchCard.id == pitch_card_id).first()
        if not card or card.project_id != project_id:
            raise ExternalError("That pitch card does not belong to this project.", 400)

    row = ExternalEngagementRequest(
        external_user_id=external_user_id, project_id=project_id,
        pitch_card_id=card.id if card else None, request_type=request_type,
        status="submitted", submitted_at=_now(),
        expertise=fields.get("expertise"),
        background=fields.get("background"),
        why_contribute=fields.get("why_contribute"),
        proposed_add=fields.get("proposed_add"),
        commitment_level=fields.get("commitment_level"),
        organization_name=fields.get("organization_name"),
        support_type=fields.get("support_type"),
        proposed_amount=fields.get("proposed_amount"),
        currency=fields.get("currency") or "KES",
        terms=fields.get("terms"),
        duration=fields.get("duration"),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return deliver(db, request_id=row.id)


def deliver(db: Session, *, request_id: str) -> ExternalEngagementRequest:
    """Deliver to the project owner's notification stream."""
    row = _require_request(db, request_id)
    row.status = "delivered"
    row.delivered_at = _now()
    row.expires_at = row.delivered_at + timedelta(days=REQUEST_EXPIRY_DAYS)
    db.commit()
    db.refresh(row)

    project = db.query(Project).filter(Project.id == row.project_id).first()
    recipients = []
    if project:
        recipients.append(project.owner_id)
        if project.supervisor_id:
            recipients.append(project.supervisor_id)

    enotify.notify_users(
        db, user_ids=recipients, event_key="engagement.request_delivered",
        subject=("New contributor request" if row.request_type == "contributor"
                 else "New sponsor request"),
        body="An external user wants to engage with your project.",
        source_type="engagement_request", source_id=row.id,
    )
    _relay_log(db, external_user_id=row.external_user_id, action="request.delivered",
               relationship_id=None, allowed=True)
    return row


def review_request(
    db: Session, *, request_id: str, actor_id: str, accept: bool,
    reason: str | None = None,
) -> dict:
    row = _require_request(db, request_id)
    project = db.query(Project).filter(Project.id == row.project_id).first()
    if not project:
        raise ExternalError("Project not found.", 404)

    from app.services import project_service as project_svc

    is_owner = project.owner_id == actor_id
    is_leader = "leader" in project_svc.member_roles(db, project.id, actor_id)
    if not (is_owner or is_leader or project.supervisor_id == actor_id):
        raise ExternalError("Only the project owner or a leader may review requests.", 403)
    if row.status not in ("submitted", "delivered", "under_review"):
        raise ExternalError(f"This request is '{row.status}'.", 409)
    if row.expires_at and row.expires_at < _now():
        row.status = "expired"
        db.commit()
        raise ExternalError("This request has expired.", 409)

    row.reviewed_by = actor_id
    row.reviewed_at = _now()
    row.decision_reason = reason

    if not accept:
        row.status = "declined"
        db.commit()
        db.refresh(row)
        enotify.emit(
            db, external_user_id=row.external_user_id,
            event_key="engagement.request_declined",
            subject="Your engagement request was declined", body=reason,
            source_id=row.id)
        return {"request_id": row.id, "status": row.status, "relationship": None}

    # Sponsor requests trigger the governance chain (§10.1).
    if row.request_type == "sponsor":
        row.status = "accepted"
        db.commit()
        result = _start_sponsorship_chain(db, request=row, actor_id=actor_id)
        enotify.emit(
            db, external_user_id=row.external_user_id,
            event_key="engagement.request_accepted",
            subject="Your sponsor request was accepted",
            body="Your institution notification and seating will follow.",
            source_id=row.id)
        return {"request_id": row.id, "status": row.status, **result}

    row.status = "accepted"
    relationship = create_relationship(
        db, request_id=row.id, actor_id=actor_id,
        relationship_type="contributor")
    return {"request_id": row.id, "status": row.status,
            "relationship": relationship.id}


def _start_sponsorship_chain(
    db: Session, *, request: ExternalEngagementRequest, actor_id: str,
) -> dict:
    """Project side: accept → notify institution → seating → LoA → witnesses."""
    from app.services import project_showcase_service as showcase

    sponsorship = showcase.accept_sponsor_request(
        db, project_id=request.project_id, actor_id=actor_id,
        sponsor_external_user_id=request.external_user_id,
        support_type=request.support_type or "financial",
        description=request.terms,
        amount=float(request.proposed_amount) if request.proposed_amount is not None else None,
        currency=request.currency or "KES",
        duration=request.duration,
        terms=request.terms,
        engagement_request_id=request.id,
    )
    return {"sponsorship_id": sponsorship.id,
            "sponsorship_status": sponsorship.status,
            "next_step": "institution_notification"}


def withdraw_request(
    db: Session, *, request_id: str, external_user_id: str,
) -> ExternalEngagementRequest:
    row = _require_request(db, request_id)
    if row.external_user_id != external_user_id:
        raise ExternalError("This request belongs to another user.", 403)
    if row.status in ("accepted", "declined", "withdrawn"):
        raise ExternalError("This request can no longer be withdrawn.", 409)
    row.status = "withdrawn"
    row.withdrawn_at = _now()
    db.commit()
    db.refresh(row)
    return row


def expire_stale_requests(db: Session) -> int:
    now = _now()
    rows = (
        db.query(ExternalEngagementRequest)
        .filter(
            ExternalEngagementRequest.status.in_(("submitted", "delivered", "under_review")),
            ExternalEngagementRequest.expires_at.isnot(None),
            ExternalEngagementRequest.expires_at <= now,
        )
        .all()
    )
    for row in rows:
        row.status = "expired"
        enotify.emit(
            db, external_user_id=row.external_user_id,
            event_key="engagement.request_expired",
            subject="Your engagement request expired", source_id=row.id)
    if rows:
        db.commit()
    return len(rows)


def _assert_request_limits(
    db: Session, *, external_user_id: str, project_id: str,
) -> None:
    now = _now()
    pending = db.query(ExternalEngagementRequest).filter(
        ExternalEngagementRequest.external_user_id == external_user_id,
        ExternalEngagementRequest.status.in_(("submitted", "delivered", "under_review")),
    ).count()
    if pending >= MAX_PENDING_REQUESTS:
        raise ExternalError(
            f"You have {MAX_PENDING_REQUESTS} pending requests. Wait for responses.", 429)

    week = db.query(ExternalEngagementRequest).filter(
        ExternalEngagementRequest.external_user_id == external_user_id,
        ExternalEngagementRequest.submitted_at >= now - timedelta(days=7),
    ).count()
    if week >= MAX_REQUESTS_PER_WEEK:
        raise ExternalError("Weekly request limit reached (20).", 429)

    month = db.query(ExternalEngagementRequest).filter(
        ExternalEngagementRequest.external_user_id == external_user_id,
        ExternalEngagementRequest.submitted_at >= now - timedelta(days=30),
    ).count()
    if month >= MAX_REQUESTS_PER_MONTH:
        raise ExternalError("Monthly request limit reached (100).", 429)

    # 30-day cooldown after a decline on the same project.
    declined = (
        db.query(ExternalEngagementRequest)
        .filter(
            ExternalEngagementRequest.external_user_id == external_user_id,
            ExternalEngagementRequest.project_id == project_id,
            ExternalEngagementRequest.status == "declined",
            ExternalEngagementRequest.reviewed_at >= now - timedelta(days=DECLINE_COOLDOWN_DAYS),
        )
        .first()
    )
    if declined:
        eligible = declined.reviewed_at + timedelta(days=DECLINE_COOLDOWN_DAYS)
        raise ExternalError(
            f"You may not re-request this project until "
            f"{eligible.date().isoformat()} ({DECLINE_COOLDOWN_DAYS}-day cooldown).", 429)

    # 14-day cooling period after three consecutive declines.
    recent = (
        db.query(ExternalEngagementRequest)
        .filter(ExternalEngagementRequest.external_user_id == external_user_id)
        .order_by(ExternalEngagementRequest.created_at.desc())
        .limit(3)
        .all()
    )
    if len(recent) == 3 and all(r.status == "declined" for r in recent):
        last = recent[0].reviewed_at or recent[0].created_at
        if last and last > now - timedelta(days=CONSECUTIVE_DECLINE_COOLING_DAYS):
            raise ExternalError(
                "Three consecutive declines triggered a 14-day cooling period.", 429)


# ============================================================================
# Relationships
# ============================================================================

def create_relationship(
    db: Session, *, request_id: str, actor_id: str, relationship_type: str,
    scope: str | None = None, terms: dict | None = None,
    duration_days: int | None = None,
) -> ExternalRelationship:
    if relationship_type not in RELATIONSHIP_TYPES:
        raise ExternalError(f"Unknown relationship type '{relationship_type}'.", 400)
    request = _require_request(db, request_id)
    if request.status != "accepted":
        raise ExternalError("The engagement request must be accepted first.", 409)

    permissions = _default_permissions(relationship_type)
    now = _now()
    row = ExternalRelationship(
        engagement_request_id=request.id, external_user_id=request.external_user_id,
        project_id=request.project_id, relationship_type=relationship_type,
        status="active", terms=terms, scope=scope or request.why_contribute,
        granted_permissions=permissions, started_at=now,
        ends_at=now + timedelta(days=duration_days) if duration_days else None,
        external_consent_at=now, internal_consent_at=now,
    )
    db.add(row)
    db.flush()

    # Consent chain: both parties recorded.
    _record_consent(db, external_user_id=request.external_user_id,
                    object_id=row.id, consent_type="engagement", scope=scope)
    db.commit()
    db.refresh(row)

    project = db.query(Project).filter(Project.id == row.project_id).first()
    recipients = []
    if project:
        recipients = [r[0] for r in db.query(ProjectMember.user_id).filter(
            ProjectMember.project_id == project.id,
            ProjectMember.status == "active").all()]

    enotify.emit(
        db, external_user_id=row.external_user_id, user_ids=recipients,
        event_key="relationship.created",
        subject="A new external relationship is active",
        body=f"Relationship type: {relationship_type}.",
        source_id=row.id)
    _relay_log(db, external_user_id=row.external_user_id,
               relationship_id=row.id, action="relationship.created", allowed=True)
    return row



def _default_permissions(relationship_type: str) -> list[str]:
    return {
        "contributor": ["view_discussions", "participate_discussions", "share_files",
                        "view_assigned_tasks", "update_assigned_tasks",
                        "view_milestones", "view_selected_documentation",
                        "message_team"],
        "sponsor": ["view_pitch_card", "view_progress", "view_milestone_completion",
                    "view_selected_documentation", "receive_reports"],
        "external_evaluator": ["evaluate_submissions"],
        "external_mentor": ["mentorship_scope"],
        "external_supervisor": ["supervision_scope"],
    }.get(relationship_type, [])


def list_relationships(
    db: Session, *, external_user_id: str | None = None, project_id: str | None = None,
    status: str | None = None,
) -> list[ExternalRelationship]:
    q = db.query(ExternalRelationship)
    if external_user_id:
        q = q.filter(ExternalRelationship.external_user_id == external_user_id)
    if project_id:
        q = q.filter(ExternalRelationship.project_id == project_id)
    if status:
        q = q.filter(ExternalRelationship.status == status)
    return q.order_by(ExternalRelationship.created_at.desc()).all()


def terminate_relationship(
    db: Session, *, relationship_id: str, actor_id: str, reason: str,
    terminated_by: str = "internal",
) -> ExternalRelationship:
    row = _require_relationship(db, relationship_id)
    row.status = "terminated"
    row.ended_at = _now()
    row.terminated_by = terminated_by
    row.termination_reason = reason
    row.granted_permissions = []
    db.commit()
    db.refresh(row)

    enotify.emit(
        db, external_user_id=row.external_user_id,
        event_key="relationship.terminated",
        subject="An external relationship has ended", body=reason,
        force=True, source_id=row.id)
    _relay_log(db, external_user_id=row.external_user_id, relationship_id=row.id,
               action="relationship.terminated", allowed=True,
               detail={"reason": reason, "by": actor_id})
    return row


def suspend_relationship(
    db: Session, *, relationship_id: str, reason: str,
) -> ExternalRelationship:
    row = _require_relationship(db, relationship_id)
    row.status = "suspended"
    row.suspended_reason = reason
    db.commit()
    db.refresh(row)
    enotify.emit(
        db, external_user_id=row.external_user_id,
        event_key="relationship.suspended",
        subject="An external relationship has been suspended", body=reason,
        force=True, source_id=row.id)
    return row


def renew_relationship(
    db: Session, *, relationship_id: str, actor_id: str, duration_days: int,
    terms: dict | None = None,
) -> ExternalRelationship:
    row = _require_relationship(db, relationship_id)
    if row.status not in ("active", "suspended"):
        raise ExternalError("Only active or suspended relationships can be renewed.", 409)
    row.ends_at = _now() + timedelta(days=duration_days)
    row.terms = terms or row.terms
    row.status = "active"
    row.suspended_reason = None
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# The Relay Service
# ============================================================================

SCOPE_KEYWORDS: dict[str, list[str]] = {
    "contributor": ["task", "code", "design", "test", "document", "progress",
                    "milestone", "workspace", "build"],
    "sponsor": ["progress", "report", "milestone", "budget", "support", "funding",
                "terms", "agreement"],
    "external_evaluator": ["evaluation", "rubric", "score", "submission"],
    "external_mentor": ["session", "goal", "mentorship", "guidance"],
    "external_supervisor": ["supervision", "progress", "milestone"],
}


def relay_message(
    db: Session, *, relationship_id: str, sender_user_id: str, sender_side: str,
    content: str, recipient_user_id: str | None = None, subject: str | None = None,
    attachments: list | None = None, source_ip: str | None = None,
) -> RelayMessage:
    """
    Every cross-boundary interaction flows through here. Rejections are
    logged, not silently dropped.
    """
    if sender_side not in ("external", "internal"):
        raise ExternalError("sender_side must be external|internal.", 400)

    row = db.query(ExternalRelationship).filter(
        ExternalRelationship.id == relationship_id).first()
    if not row:
        _relay_log(db, external_user_id=None, relationship_id=relationship_id,
                   action="message.rejected", allowed=False,
                   reject_reason="relationship not found", source_ip=source_ip)
        raise ExternalError("Relationship not found.", 404)

    # 1. External user must be verified.
    external = db.query(ExternalUser).filter(
        ExternalUser.id == row.external_user_id).first()
    if not external or external.verification_status != "approved":
        _relay_log(db, external_user_id=row.external_user_id,
                   relationship_id=relationship_id, action="message.rejected",
                   allowed=False, reject_reason="external user not verified",
                   source_ip=source_ip)
        raise ExternalError("Your account must be verified to send messages.", 403)

    # 2. Relationship must be active.
    if row.status != "active":
        _relay_log(db, external_user_id=row.external_user_id,
                   relationship_id=relationship_id, action="message.rejected",
                   allowed=False, reject_reason=f"relationship {row.status}",
                   source_ip=source_ip)
        raise ExternalError(
            f"Communication is disabled: the relationship is {row.status}.", 403)

    # 3. Consent must still be current.
    consent = db.query(ExternalConsentRecord).filter(
        ExternalConsentRecord.external_user_id == row.external_user_id,
        ExternalConsentRecord.object_type == "relationship",
        ExternalConsentRecord.object_id == relationship_id,
        ExternalConsentRecord.status == "granted",
    ).first()
    if not consent:
        _relay_log(db, external_user_id=row.external_user_id,
                   relationship_id=relationship_id, action="message.rejected",
                   allowed=False, reject_reason="consent not current",
                   source_ip=source_ip)
        raise ExternalError("Consent for this relationship is not current.", 403)

    # 4. Message must be in scope (do NOT reject silently — flag instead).
    flagged, flag_reason = _scope_check(row, content)

    # 5. Rate limit.
    day_ago = _now() - timedelta(days=1)
    count = db.query(RelayMessage).filter(
        RelayMessage.relationship_id == relationship_id,
        RelayMessage.created_at >= day_ago,
    ).count()
    if count >= MESSAGES_PER_RELATIONSHIP_PER_DAY:
        _relay_log(db, external_user_id=row.external_user_id,
                   relationship_id=relationship_id, action="message.rate_limited",
                   allowed=False, reject_reason="daily message cap", source_ip=source_ip)
        raise ExternalError("Daily message limit for this relationship reached (100).", 429)

    # 6. Recipient must be in scope.
    if recipient_user_id and not _recipient_in_scope(db, row, recipient_user_id):
        _relay_log(db, external_user_id=row.external_user_id,
                   relationship_id=relationship_id, action="message.rejected",
                   allowed=False, reject_reason="recipient not in scope",
                   source_ip=source_ip)
        raise ExternalError("That recipient is not part of this relationship.", 403)

    message = RelayMessage(
        relationship_id=relationship_id, sender_side=sender_side,
        sender_user_id=sender_user_id, recipient_user_id=recipient_user_id,
        subject=subject, content=content, attachments=attachments or [],
        flagged_for_moderation=flagged, flag_reason=flag_reason,
        moderation_status="flagged" if flagged else "clear",
        delivered_at=_now(),
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    _relay_log(
        db, external_user_id=row.external_user_id, relationship_id=relationship_id,
        action="message.relayed", allowed=True, source_ip=source_ip,
        payload_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
        detail={"flagged": flagged, "flag_reason": flag_reason},
    )
    return message


def _scope_check(row: ExternalRelationship, content: str) -> tuple[bool, str | None]:
    keywords = SCOPE_KEYWORDS.get(row.relationship_type, [])
    if not keywords:
        return False, None
    lowered = (content or "").lower()
    if any(k in lowered for k in keywords):
        return False, None
    # Outside the stated scope: flag for moderation, do not reject silently.
    return True, "Message may fall outside the relationship scope."


def _recipient_in_scope(
    db: Session, row: ExternalRelationship, recipient_user_id: str,
) -> bool:
    project = db.query(Project).filter(Project.id == row.project_id).first()
    if not project:
        return False
    if project.owner_id == recipient_user_id:
        return True
    if project.supervisor_id == recipient_user_id:
        return True
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project.id,
        ProjectMember.user_id == recipient_user_id,
        ProjectMember.status == "active",
    ).first()
    return bool(member)


def list_relay_messages(
    db: Session, *, relationship_id: str, viewer_id: str, limit: int = 100,
) -> list[dict]:
    row = _require_relationship(db, relationship_id)
    _assert_relationship_access(db, row, viewer_id)
    messages = (
        db.query(RelayMessage)
        .filter(RelayMessage.relationship_id == relationship_id)
        .order_by(RelayMessage.created_at.asc())
        .limit(limit)
        .all()
    )
    return [
        {"id": m.id, "sender_side": m.sender_side, "subject": m.subject,
         "content": m.content, "attachments": m.attachments or [],
         "at": m.created_at, "flagged": m.flagged_for_moderation}
        for m in messages
    ]


def _assert_relationship_access(
    db: Session, row: ExternalRelationship, viewer_id: str,
) -> None:
    external = db.query(ExternalUser).filter(ExternalUser.id == row.external_user_id).first()
    if external and external.user_id == viewer_id:
        return
    roles, _ = resolve_user_permissions(db, viewer_id)
    if {"platform_admin", "super_admin"} & set(roles or []):
        return
    if _recipient_in_scope(db, row, viewer_id):
        return
    raise ExternalError("You do not have access to this relationship.", 403)


def _relay_log(
    db: Session, *, external_user_id: str | None, relationship_id: str | None,
    action: str, allowed: bool, reject_reason: str | None = None,
    source_ip: str | None = None, payload_hash: str | None = None,
    detail: dict | None = None,
) -> None:
    db.add(RelayAuditLog(
        external_user_id=external_user_id, relationship_id=relationship_id,
        action=action, allowed=allowed, reject_reason=reject_reason,
        source_ip=source_ip, payload_hash=payload_hash, detail=detail,
    ))
    db.commit()


def relay_audit_trail(
    db: Session, *, relationship_id: str | None = None,
    external_user_id: str | None = None, limit: int = 200,
) -> list[RelayAuditLog]:
    q = db.query(RelayAuditLog)
    if relationship_id:
        q = q.filter(RelayAuditLog.relationship_id == relationship_id)
    if external_user_id:
        q = q.filter(RelayAuditLog.external_user_id == external_user_id)
    return q.order_by(RelayAuditLog.created_at.desc()).limit(limit).all()


# ============================================================================
# Consent chain
# ============================================================================

def _record_consent(
    db: Session, *, external_user_id: str, object_id: str, consent_type: str,
    scope: str | None = None,
) -> ExternalConsentRecord:
    row = ExternalConsentRecord(
        external_user_id=external_user_id, consent_type=consent_type,
        object_type="relationship", object_id=object_id, scope=scope,
        status="granted", granted_at=_now(),
    )
    db.add(row)
    db.flush()
    return row


def record_consent(
    db: Session, *, external_user_id: str, consent_type: str, object_type: str,
    object_id: str, scope: str | None = None,
) -> ExternalConsentRecord:
    row = ExternalConsentRecord(
        external_user_id=external_user_id, consent_type=consent_type,
        object_type=object_type, object_id=object_id, scope=scope,
        status="granted", granted_at=_now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def withdraw_consent(
    db: Session, *, external_user_id: str, consent_type: str, object_type: str,
    object_id: str, reason: str | None = None,
) -> dict:
    rows = db.query(ExternalConsentRecord).filter(
        ExternalConsentRecord.external_user_id == external_user_id,
        ExternalConsentRecord.consent_type == consent_type,
        ExternalConsentRecord.object_type == object_type,
        ExternalConsentRecord.object_id == object_id,
        ExternalConsentRecord.status == "granted",
    ).all()
    for row in rows:
        row.status = "withdrawn"
        row.withdrawn_at = _now()
        row.withdrawn_reason = reason
    db.commit()

    # Consent revocation on a relationship makes it read-only immediately.
    if object_type == "relationship":
        rel = db.query(ExternalRelationship).filter(
            ExternalRelationship.id == object_id).first()
        if rel and rel.status == "active":
            rel.status = "terminated"
            rel.ended_at = _now()
            rel.terminated_by = "external"
            rel.termination_reason = reason or "Consent withdrawn."
            rel.granted_permissions = []
            db.commit()
    return {"withdrawn": len(rows)}


def consent_records(
    db: Session, *, external_user_id: str, object_type: str | None = None,
    object_id: str | None = None,
) -> list[ExternalConsentRecord]:
    q = db.query(ExternalConsentRecord).filter(
        ExternalConsentRecord.external_user_id == external_user_id)
    if object_type:
        q = q.filter(ExternalConsentRecord.object_type == object_type)
    if object_id:
        q = q.filter(ExternalConsentRecord.object_id == object_id)
    return q.order_by(ExternalConsentRecord.created_at.desc()).all()


# ============================================================================
# External dashboard
# ============================================================================

def dashboard(db: Session, *, external_user_id: str) -> dict:
    capabilities = verify_svc.capabilities(
        db, verify_svc.get(db, external_user_id))
    relationships = list_relationships(db, external_user_id=external_user_id)
    requests = (
        db.query(ExternalEngagementRequest)
        .filter(ExternalEngagementRequest.external_user_id == external_user_id)
        .order_by(ExternalEngagementRequest.created_at.desc())
        .limit(50)
        .all()
    )
    from app.models.pwa_external import ExternalOpportunity, ExternalModerationAction

    opportunities = (
        db.query(ExternalOpportunity)
        .filter(ExternalOpportunity.external_user_id == external_user_id)
        .order_by(ExternalOpportunity.created_at.desc())
        .limit(50)
        .all()
    )
    moderation = (
        db.query(ExternalModerationAction)
        .filter(ExternalModerationAction.external_user_id == external_user_id)
        .order_by(ExternalModerationAction.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "capabilities": capabilities,
        "relationships": [
            {"id": r.id, "type": r.relationship_type, "status": r.status,
             "project_id": r.project_id, "started_at": r.started_at,
             "ends_at": r.ends_at, "permissions": r.granted_permissions or []}
            for r in relationships
        ],
        "engagement_requests": [
            {"id": r.id, "type": r.request_type, "status": r.status,
             "project_id": r.project_id, "submitted_at": r.submitted_at}
            for r in requests
        ],
        "opportunities": [
            {"id": o.id, "title": o.title, "type": o.opportunity_type,
             "status": o.status, "views": o.view_count}
            for o in opportunities
        ],
        "moderation": [
            {"id": m.id, "action": m.action_type, "status": m.status,
             "reason": m.reason, "at": m.created_at}
            for m in moderation
        ],
        "analytics": {
            "active_relationships": sum(1 for r in relationships if r.status == "active"),
            "pending_requests": sum(
                1 for r in requests
                if r.status in ("submitted", "delivered", "under_review")),
            "published_opportunities": sum(1 for o in opportunities if o.status == "published"),
        },
    }


# ============================================================================
# Helpers
# ============================================================================

def _require_request(db: Session, request_id: str) -> ExternalEngagementRequest:
    row = db.query(ExternalEngagementRequest).filter(
        ExternalEngagementRequest.id == request_id).first()
    if not row:
        raise ExternalError("Engagement request not found.", 404)
    return row


def _require_relationship(db: Session, relationship_id: str) -> ExternalRelationship:
    row = db.query(ExternalRelationship).filter(
        ExternalRelationship.id == relationship_id).first()
    if not row:
        raise ExternalError("Relationship not found.", 404)
    return row
