"""Module 013 — PWA & External Engagement : API router."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas import pwa_external as s
from app.services import external_engagement_service as eng
from app.services import external_opportunity_service as opp
from app.services import external_verification_service as ver
from app.services.external_verification_service import ExternalError

router = APIRouter(tags=["PWA & External"])


def _err(e):
    raise HTTPException(getattr(e, "status_code", 400), getattr(e, "message", str(e)))


def _me(db: Session, current_user: User):
    """Resolve the external user record linked to the caller's credential row."""
    external = ver.get_by_user(db, current_user.id)
    if not external:
        raise HTTPException(403, "This account has no external profile.")
    return external


# ============================================================================
# Onboarding + verification
# ============================================================================

@router.post("/external/register", status_code=201)
def register(payload: s.ExternalRegister, db: Session = Depends(get_db)):
    try:
        row = ver.register_external_user(
            db, external_user_type=payload.external_user_type,
            email=payload.email, full_name=payload.full_name,
            user_id=payload.user_id)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "verification_status": row.verification_status,
            "preview_mode": True}


@router.post("/external/{external_user_id}/email-verified")
def email_verified(external_user_id: str, db: Session = Depends(get_db)):
    try:
        row = ver.mark_email_verified(db, external_user_id=external_user_id)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "email_verified": row.email_verified}


@router.get("/external/me")
def my_profile(current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    external = _me(db, current_user)
    return {
        "id": external.id,
        "external_user_type": external.external_user_type,
        "full_name": external.full_name,
        "email": external.email,
        "organization_name": external.organization_name,
        "verification_status": external.verification_status,
        "capabilities": ver.capabilities(db, external),
        "required_documents": ver.REQUIRED_DOCUMENTS.get(external.external_user_type, []),
        "approval_authority": ver.APPROVAL_AUTHORITY.get(external.external_user_type, []),
    }


@router.patch("/external/me")
def update_my_profile(payload: s.ProfileUpdate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    external = _me(db, current_user)
    try:
        row = ver.update_profile(
            db, external_user_id=external.id,
            changes=payload.model_dump(exclude_none=True))
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "verification_status": row.verification_status}


@router.post("/external/me/verification")
def submit_verification(payload: s.VerificationSubmit,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    external = _me(db, current_user)
    try:
        return ver.submit_verification(
            db, external_user_id=external.id,
            documents=[d.model_dump() for d in payload.documents])
    except ExternalError as e:
        _err(e)


@router.post("/external/{external_user_id}/review")
def review_verification(external_user_id: str, payload: s.VerificationDecision,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = ver.review_verification(
            db, external_user_id=external_user_id, actor_id=current_user.id,
            decision=payload.decision, reason=payload.reason,
            reviewer_role=payload.reviewer_role)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "decision": row.decision,
            "expires_at": row.verification_expires_at}


@router.post("/external/{external_user_id}/request-reverification")
def trigger_reverification(external_user_id: str, payload: s.ReverificationTrigger,
                           current_user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    try:
        row = ver.trigger_reverification(
            db, external_user_id=external_user_id, actor_id=current_user.id,
            reason=payload.reason)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "verification_status": row.verification_status}


@router.post("/external/system/expire-reverifications")
def expire_reverifications(db: Session = Depends(get_db)):
    return {"expired": ver.expire_reverifications(db)}


@router.get("/external/{external_user_id}/capabilities")
def capabilities(external_user_id: str, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        return ver.capabilities(db, ver.get(db, external_user_id))
    except ExternalError as e:
        _err(e)


# ============================================================================
# Dashboard
# ============================================================================

@router.get("/external/me/dashboard")
def dashboard(current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    external = _me(db, current_user)
    return eng.dashboard(db, external_user_id=external.id)


# ============================================================================
# Engagement requests
# ============================================================================

@router.post("/external/engagement-requests", status_code=201)
def create_request(payload: dict,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    external = _me(db, current_user)
    try:
        row = eng.create_request(db, external_user_id=external.id, **payload)
    except (ExternalError, TypeError) as e:
        if isinstance(e, ExternalError):
            _err(e)
        raise HTTPException(400, f"Invalid request payload: {e}")
    return {"id": row.id, "status": row.status}


@router.post("/external/engagement-requests/{request_id}/withdraw")
def withdraw_request(request_id: str,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    external = _me(db, current_user)
    try:
        row = eng.withdraw_request(db, request_id=request_id,
                                   external_user_id=external.id)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/engagement-requests/{request_id}/review")
def review_request(request_id: str, payload: s.RequestDecision,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        return eng.review_request(
            db, request_id=request_id, actor_id=current_user.id,
            accept=payload.accept, reason=payload.reason)
    except ExternalError as e:
        _err(e)


@router.post("/engagement-requests/system/expire")
def expire_requests(db: Session = Depends(get_db)):
    return {"expired": eng.expire_stale_requests(db)}


# ============================================================================
# Relationships + relay
# ============================================================================

@router.post("/engagement-requests/{request_id}/relationship", status_code=201)
def create_relationship(request_id: str, payload: s.RelationshipCreate,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = eng.create_relationship(
            db, request_id=request_id, actor_id=current_user.id,
            relationship_type=payload.relationship_type, scope=payload.scope,
            terms=payload.terms, duration_days=payload.duration_days)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status,
            "permissions": row.granted_permissions}


@router.get("/external-relationships")
def list_relationships(project_id: str | None = None, status: str | None = None,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    external = ver.get_by_user(db, current_user.id)
    rows = eng.list_relationships(
        db, external_user_id=external.id if external else None,
        project_id=project_id, status=status)
    return [
        {"id": r.id, "type": r.relationship_type, "status": r.status,
         "project_id": r.project_id, "started_at": r.started_at,
         "ends_at": r.ends_at}
        for r in rows
    ]


@router.post("/external-relationships/{relationship_id}/terminate")
def terminate_relationship(relationship_id: str, payload: s.TerminationRequest,
                           current_user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    try:
        row = eng.terminate_relationship(
            db, relationship_id=relationship_id, actor_id=current_user.id,
            reason=payload.reason, terminated_by="internal")
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/external-relationships/{relationship_id}/suspend")
def suspend_relationship(relationship_id: str, payload: s.TerminationRequest,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    try:
        row = eng.suspend_relationship(db, relationship_id=relationship_id,
                                       reason=payload.reason)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/external-relationships/{relationship_id}/renew")
def renew_relationship(relationship_id: str, payload: s.RelationshipRenew,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = eng.renew_relationship(
            db, relationship_id=relationship_id, actor_id=current_user.id,
            duration_days=payload.duration_days, terms=payload.terms)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "ends_at": row.ends_at}


@router.post("/external-relationships/{relationship_id}/messages", status_code=201)
def relay_message(relationship_id: str, payload: s.RelayMessageSend,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    external = ver.get_by_user(db, current_user.id)
    side = "external" if external else "internal"
    try:
        row = eng.relay_message(
            db, relationship_id=relationship_id, sender_user_id=current_user.id,
            sender_side=side, content=payload.content,
            recipient_user_id=payload.recipient_user_id, subject=payload.subject,
            attachments=payload.attachments)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "flagged": row.flagged_for_moderation,
            "flag_reason": row.flag_reason}


@router.get("/external-relationships/{relationship_id}/messages")
def list_relay_messages(relationship_id: str, limit: int = Query(100, ge=1, le=500),
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        return eng.list_relay_messages(db, relationship_id=relationship_id,
                                       viewer_id=current_user.id, limit=limit)
    except ExternalError as e:
        _err(e)


@router.get("/external-relationships/{relationship_id}/audit")
def relay_audit(relationship_id: str, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    rows = eng.relay_audit_trail(db, relationship_id=relationship_id)
    return [
        {"id": r.id, "action": r.action, "allowed": r.allowed,
         "reject_reason": r.reject_reason, "at": r.created_at}
        for r in rows
    ]


# ============================================================================
# Consent
# ============================================================================

@router.post("/external/consent", status_code=201)
def record_consent(payload: s.ConsentRecordRequest,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    external = _me(db, current_user)
    try:
        row = eng.record_consent(
            db, external_user_id=external.id, consent_type=payload.consent_type,
            object_type=payload.object_type, object_id=payload.object_id,
            scope=payload.scope)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "granted_at": row.granted_at}


@router.post("/external/consent/withdraw")
def withdraw_consent(payload: s.ConsentWithdrawRequest,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    external = _me(db, current_user)
    return eng.withdraw_consent(
        db, external_user_id=external.id, consent_type=payload.consent_type,
        object_type=payload.object_type, object_id=payload.object_id,
        reason=payload.reason)


@router.get("/external/consent")
def consent_records(object_type: str | None = None, object_id: str | None = None,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    external = _me(db, current_user)
    rows = eng.consent_records(db, external_user_id=external.id,
                               object_type=object_type, object_id=object_id)
    return [
        {"id": r.id, "consent_type": r.consent_type, "object_type": r.object_type,
         "object_id": r.object_id, "status": r.status, "granted_at": r.granted_at,
         "withdrawn_at": r.withdrawn_at}
        for r in rows
    ]


# ============================================================================
# Opportunities
# ============================================================================

@router.post("/external/opportunities", status_code=201)
def create_opportunity(payload: s.OpportunityCreate,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    external = _me(db, current_user)
    try:
        row = opp.create_opportunity(
            db, external_user_id=external.id, **payload.model_dump())
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/opportunities")
def browse_opportunities(opportunity_type: str | None = None,
                         location: str | None = None, remote_only: bool = False,
                         search: str | None = None,
                         limit: int = Query(50, ge=1, le=200),
                         offset: int = Query(0, ge=0),
                         db: Session = Depends(get_db)):
    rows = opp.browse_opportunities(
        db, opportunity_type=opportunity_type, location=location,
        remote_only=remote_only, search=search, limit=limit, offset=offset)
    return [
        {"id": r.id, "title": r.title, "type": r.opportunity_type,
         "organization": r.organization_name, "location": r.location,
         "is_remote": r.is_remote, "deadline": r.deadline,
         "application_url": r.application_url}
        for r in rows
    ]


@router.post("/opportunities/{opportunity_id}/review")
def review_opportunity(opportunity_id: str, payload: s.OpportunityReview,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = opp.review_opportunity(
            db, opportunity_id=opportunity_id, actor_id=current_user.id,
            approve=payload.approve, notes=payload.notes)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/opportunities/{opportunity_id}/close")
def close_opportunity(opportunity_id: str, payload: s.OpportunityClose,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = opp.close_opportunity(
            db, opportunity_id=opportunity_id, actor_id=current_user.id,
            reason=payload.reason)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/opportunities/system/expire")
def expire_opportunities(db: Session = Depends(get_db)):
    return {"expired": opp.expire_stale_opportunities(db)}


@router.get("/opportunities/{opportunity_id}/matches")
def match_opportunity(opportunity_id: str, limit: int = Query(50, ge=1, le=500),
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        return opp.match_opportunity(db, opportunity_id=opportunity_id, limit=limit)
    except ExternalError as e:
        _err(e)


@router.get("/opportunities/for-me")
def opportunities_for_me(limit: int = Query(20, ge=1, le=100),
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    return opp.suggest_for_student(db, student_id=current_user.id, limit=limit)


@router.post("/opportunity-matches/{match_id}/share")
def share_with_poster(match_id: str, current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = opp.share_with_poster(db, match_id=match_id, student_id=current_user.id)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "shared_with_poster": row.shared_with_poster}


# ============================================================================
# Moderation + abuse
# ============================================================================

@router.post("/external-moderation", status_code=201)
def apply_moderation(payload: s.ModerationApply,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = opp.apply_moderation(db, actor_id=current_user.id, **payload.model_dump())
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "action": row.action_type, "status": row.status}


@router.get("/external-moderation")
def moderation_queue(status: str | None = "active",
                     limit: int = Query(100, ge=1, le=500),
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    rows = opp.moderation_queue(db, status=status, limit=limit)
    return [
        {"id": r.id, "external_user_id": r.external_user_id,
         "action": r.action_type, "reason": r.reason, "status": r.status,
         "at": r.created_at}
        for r in rows
    ]


@router.post("/external-moderation/{action_id}/appeal", status_code=201)
def appeal_moderation(action_id: str, payload: s.ModerationAppealCreate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    external = _me(db, current_user)
    try:
        row = opp.appeal_moderation(
            db, action_id=action_id, external_user_id=external.id,
            reason=payload.reason)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/external-moderation-appeals/{appeal_id}/decide")
def decide_moderation_appeal(appeal_id: str, payload: s.ModerationAppealDecide,
                             current_user: User = Depends(get_current_user),
                             db: Session = Depends(get_db)):
    try:
        row = opp.decide_moderation_appeal(
            db, appeal_id=appeal_id, actor_id=current_user.id,
            outcome=payload.outcome, notes=payload.notes)
    except ExternalError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "outcome": row.outcome}


@router.post("/external-abuse-signals/{signal_id}/respond")
def respond_to_signal(signal_id: str, payload: s.AbuseResponse,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        return opp.respond_to_signal(
            db, signal_id=signal_id, actor_id=current_user.id,
            action=payload.action, notes=payload.notes,
            issue_moderation=payload.issue_moderation)
    except ExternalError as e:
        _err(e)
