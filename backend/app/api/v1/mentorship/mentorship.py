"""Module 008 — Mentorship : API router."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas import mentorship as s
from app.services import mentor_certification_service as cert_svc
from app.services import mentor_profile_service as profile_svc
from app.services import mentorship_feedback_service as fb_svc
from app.services import mentorship_service as svc
from app.services.mentor_profile_service import MentorError

router = APIRouter(tags=["Mentorship"])


def _err(e):
    raise HTTPException(getattr(e, "status_code", 400), getattr(e, "message", str(e)))


# ============================================================================
# Directory + profiles
# ============================================================================

@router.get("/mentors")
def browse_directory(
    field: str | None = None, expertise: str | None = None, archetype: str | None = None,
    availability: str | None = None, category: str | None = None,
    institution_id: str | None = None, mentorship_type: str | None = None,
    domain: str | None = None, search: str | None = None,
    limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return profile_svc.browse_directory(
            db, field=field, expertise=expertise, archetype=archetype,
            availability=availability, category=category,
            institution_id=institution_id, mentorship_type=mentorship_type,
            domain=domain, search=search, limit=limit, offset=offset)
    except MentorError as e:
        _err(e)


@router.get("/mentors/{mentor_profile_id}")
def get_mentor(mentor_profile_id: str, db: Session = Depends(get_db)):
    try:
        profile = profile_svc.get_profile(db, mentor_profile_id)
        return profile_svc.profile_public_view(db, profile)
    except MentorError as e:
        _err(e)


@router.get("/mentors/me/profile")
def my_mentor_profile(current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    profile = profile_svc.profile_for_user(db, current_user.id)
    if not profile:
        raise HTTPException(404, "You do not have a mentor profile.")
    return profile_svc.profile_public_view(db, profile)


@router.post("/mentors/internal", status_code=201)
def create_internal_profile(payload: s.InternalProfileCreate,
                            current_user: User = Depends(get_current_user),
                            db: Session = Depends(get_db)):
    try:
        row = profile_svc.create_internal_profile(
            db, actor_id=current_user.id, **payload.model_dump())
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.certification_status, "archetype": row.archetype}


@router.post("/mentors/external", status_code=201)
def create_external_profile(payload: s.ExternalProfileCreate,
                            current_user: User = Depends(get_current_user),
                            db: Session = Depends(get_db)):
    try:
        row = profile_svc.register_external_profile(
            db, actor_id=current_user.id, **payload.model_dump())
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.certification_status, "archetype": row.archetype}


@router.post("/mentors/{mentor_profile_id}/approve")
def approve_external(mentor_profile_id: str, payload: s.ProfileApproval,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = profile_svc.approve_external_profile(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            approved=payload.approved, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.certification_status}


@router.patch("/mentors/{mentor_profile_id}")
def update_profile(mentor_profile_id: str, payload: s.ProfileUpdate,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = profile_svc.update_profile(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            changes=payload.model_dump(exclude_none=True))
    except MentorError as e:
        _err(e)
    return {"id": row.id, "archetype": row.archetype}


@router.post("/mentors/{mentor_profile_id}/competency")
def set_competency(mentor_profile_id: str, payload: s.CompetencySet,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = profile_svc.set_competency(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            theory=payload.theory, practical=payload.practical, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "archetype": row.archetype,
            "theory": row.theory_competency, "practical": row.practical_competency}


@router.put("/mentors/{mentor_profile_id}/availability")
def set_availability(mentor_profile_id: str, payload: s.AvailabilitySet,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        rows = profile_svc.set_availability(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            slots=[slot.model_dump() for slot in payload.slots])
    except MentorError as e:
        _err(e)
    return {"slots": len(rows)}


# ============================================================================
# Certification
# ============================================================================

@router.post("/mentor-candidates/identify")
def identify_candidates(institution_id: str | None = None,
                        limit: int = Query(50, ge=1, le=200),
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        rows = cert_svc.identify_candidates(
            db, actor_id=current_user.id, institution_id=institution_id, limit=limit)
    except MentorError as e:
        _err(e)
    return [{"id": r.id, "user_id": r.user_id, "reason": r.identified_reason}
            for r in rows]


@router.post("/mentor-candidates/{candidate_id}/invite")
def invite_candidate(candidate_id: str,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = cert_svc.invite_candidate(db, candidate_id=candidate_id,
                                       actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentor-candidates/{candidate_id}/respond")
def respond_invitation(candidate_id: str, payload: s.CandidateResponse,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = cert_svc.respond_to_invitation(
            db, candidate_id=candidate_id, user_id=current_user.id,
            accept=payload.accept, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentor-candidates/{candidate_id}/certification")
def open_certification(candidate_id: str,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        return cert_svc.open_certification(db, candidate_id=candidate_id,
                                          actor_id=current_user.id)
    except MentorError as e:
        _err(e)


@router.get("/mentor-candidates/{candidate_id}/progress")
def certification_progress(candidate_id: str,
                           current_user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    try:
        return cert_svc.certification_progress(db, candidate_id=candidate_id)
    except MentorError as e:
        _err(e)


@router.post("/mentor-candidates/{candidate_id}/stages")
def sign_off_stage(candidate_id: str, payload: s.StageSignOff,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = cert_svc.sign_off_stage(
            db, candidate_id=candidate_id, actor_id=current_user.id,
            stage=payload.stage, evidence=payload.evidence,
            defer_reason=payload.defer_reason)
    except MentorError as e:
        _err(e)
    return {"stage": row.stage, "status": row.status, "note": row.deferral_reason}


@router.post("/mentor-candidates/{candidate_id}/training")
def complete_training(candidate_id: str, payload: s.TrainingComplete,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = cert_svc.complete_training_module(
            db, candidate_id=candidate_id, actor_id=current_user.id,
            module_key=payload.module_key, assessment_score=payload.assessment_score)
    except MentorError as e:
        _err(e)
    return {"module": row.module_key, "status": row.status, "passed": row.passed}


@router.post("/mentor-candidates/{candidate_id}/experience")
def log_experience(candidate_id: str, payload: s.SupervisedExperience,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = cert_svc.log_supervised_experience(
            db, candidate_id=candidate_id, actor_id=current_user.id,
            phase=payload.phase, supervising_mentor_id=payload.supervising_mentor_id,
            sessions_observed=payload.sessions_observed, notes=payload.notes)
    except MentorError as e:
        _err(e)
    return {"phase": row.phase, "status": row.status,
            "sessions": row.sessions_observed}


@router.post("/mentor-candidates/{candidate_id}/panel-review")
def submit_panel_review(candidate_id: str, payload: s.PanelReviewSubmit,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = cert_svc.submit_panel_review(
            db, candidate_id=candidate_id, actor_id=current_user.id,
            panel_members=payload.panel_members, decision=payload.decision,
            notes=payload.notes, recommended_archetype=payload.recommended_archetype)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "decision": row.decision}


@router.post("/mentor-candidates/{candidate_id}/conduct")
def sign_conduct(candidate_id: str, payload: s.ConductSign,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = cert_svc.sign_code_of_conduct(
            db, candidate_id=candidate_id, user_id=current_user.id,
            version=payload.version, signature_ref=payload.signature_ref)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "version": row.version, "signed_at": row.signed_at}


@router.post("/mentor-candidates/{candidate_id}/grant")
def grant_certification(candidate_id: str, payload: s.GrantCertification,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = cert_svc.grant_certification(
            db, candidate_id=candidate_id, actor_id=current_user.id,
            theory=payload.theory, practical=payload.practical)
    except MentorError as e:
        _err(e)
    return {"mentor_profile_id": row.id, "status": row.certification_status,
            "archetype": row.archetype,
            "expires_at": row.certification_expires_at}


@router.post("/mentors/{mentor_profile_id}/renew")
def renew(mentor_profile_id: str, payload: s.RenewCertification,
          current_user: User = Depends(get_current_user),
          db: Session = Depends(get_db)):
    try:
        row = cert_svc.renew_certification(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            activity_evidence=payload.activity_evidence,
            training_updated=payload.training_updated)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.certification_status,
            "expires_at": row.certification_expires_at}


@router.post("/mentors/{mentor_profile_id}/suspend")
def suspend(mentor_profile_id: str, payload: s.SuspendCertification,
            current_user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    try:
        row = cert_svc.suspend_certification(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            reason=payload.reason, freeze_mentorships=payload.freeze_mentorships)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.certification_status}


@router.post("/mentors/{mentor_profile_id}/revoke")
def revoke(mentor_profile_id: str, payload: s.RevokeCertification,
           current_user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    try:
        row = cert_svc.revoke_certification(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            reason=payload.reason, close_mentorships=payload.close_mentorships)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.certification_status}


@router.post("/mentors/system/maintenance")
def certification_maintenance(current_user: User = Depends(get_current_user),
                              db: Session = Depends(get_db)):
    if not profile_svc._is_mentorship_admin(db, current_user.id):
        raise HTTPException(403, "Mentorship administration required.")
    return {
        "expired": cert_svc.expire_stale_certifications(db),
        "renewal_reminders": cert_svc.issue_renewal_reminders(db),
    }


# ============================================================================
# Matching
# ============================================================================

@router.post("/mentor-match-requests", status_code=201)
def create_match_request(payload: s.MatchRequestCreate,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    try:
        row = profile_svc.create_match_request(
            db, mentee_id=current_user.id,
            directed_by=payload.directed_by, **payload.model_dump(exclude={"directed_by"}))
    except MentorError as e:
        _err(e)
    return {"id": row.id, "suggestions": row.suggestions}


@router.get("/mentor-match-requests/{request_id}/suggestions")
def suggestions(request_id: str, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        return profile_svc.suggest_matches(db, request_id=request_id)
    except MentorError as e:
        _err(e)


@router.post("/mentor-match-requests/{request_id}/decide")
def decide_match(request_id: str, payload: s.MatchDecision,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = profile_svc.decide_match_request(
            db, request_id=request_id, actor_id=current_user.id,
            mentor_profile_id=payload.mentor_profile_id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


# ============================================================================
# Individual mentorship
# ============================================================================

@router.post("/mentorships", status_code=201)
def request_mentorship(payload: s.MentorshipRequest,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = svc.request_mentorship(
            db, mentee_id=current_user.id, **payload.model_dump())
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorships/{relationship_id}/respond")
def respond_mentorship(relationship_id: str, payload: s.RequestDecision,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = svc.respond_to_request(
            db, relationship_id=relationship_id, actor_id=current_user.id,
            accept=payload.accept, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/mentorships")
def list_mentorships(as_mentor: bool = False, status: str | None = None,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    rows = svc.list_relationships(db, user_id=current_user.id,
                                  as_mentor=as_mentor, status=status)
    return [
        {"id": r.id, "mentor_profile_id": r.mentor_profile_id,
         "mentee_id": r.mentee_id, "status": r.status, "type": r.mentorship_type,
         "scope": r.scope, "started_at": r.start_date}
        for r in rows
    ]


@router.post("/mentorships/{relationship_id}/scope")
def change_scope(relationship_id: str, payload: s.ScopeChange,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = svc.change_scope(db, relationship_id=relationship_id,
                               actor_id=current_user.id, scope=payload.scope)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "scope": row.scope}


@router.post("/mentorships/{relationship_id}/terminate")
def terminate(relationship_id: str, payload: s.ReasonRequest,
              current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    try:
        row = svc.terminate_mentorship(db, relationship_id=relationship_id,
                                      actor_id=current_user.id, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorships/{relationship_id}/suspend")
def suspend_relationship(relationship_id: str, payload: s.ReasonRequest,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    try:
        row = svc.suspend_relationship(
            db, relationship_id=relationship_id, actor_id=current_user.id,
            reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorships/{relationship_id}/resume")
def resume_relationship(relationship_id: str,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = svc.resume_relationship(db, relationship_id=relationship_id,
                                     actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.delete("/mentorships/{relationship_id}/close")
def end_mentorship(relationship_id: str,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = svc.list_relationships(db, user_id=current_user.id)
        target = next((r for r in row if r.id == relationship_id), None)
        if not target:
            raise MentorError("You are not part of this mentorship.", 403)
        out = svc.terminate_mentorship(
            db, relationship_id=relationship_id, actor_id=current_user.id,
            reason="Ended by participant.")
    except MentorError as e:
        _err(e)
    return {"id": out.id, "status": out.status}


# ============================================================================
# Group mentorship
# ============================================================================

@router.post("/group-mentorships", status_code=201)
def request_group_mentorship(payload: s.GroupMentorshipRequest,
                             current_user: User = Depends(get_current_user),
                             db: Session = Depends(get_db)):
    try:
        row = svc.request_group_mentorship(
            db, group_id=payload.group_id, actor_id=current_user.id,
            mentor_profile_id=payload.mentor_profile_id, mode=payload.mode,
            need_profile=payload.need_profile,
            proposed_start=payload.proposed_start,
            proposed_end=payload.proposed_end,
            short_term_goals=payload.short_term_goals)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/group-mentorships/{engagement_id}/respond")
def respond_group(engagement_id: str, payload: s.RequestDecision,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = svc.respond_group_request(
            db, engagement_id=engagement_id, actor_id=current_user.id,
            accept=payload.accept, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/group-mentorships/{engagement_id}/consent")
def member_consent(engagement_id: str, payload: s.ConsentDecision,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = svc.grant_member_consent(
            db, engagement_id=engagement_id, user_id=current_user.id,
            granted=payload.granted)
    except MentorError as e:
        _err(e)
    return {"engagement_id": row.engagement_id, "consent": row.consent_status}


@router.post("/group-mentorships/{engagement_id}/start")
def start_group(engagement_id: str,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = svc.start_group_engagement(db, engagement_id=engagement_id,
                                        actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/group-mentorships/{engagement_id}/conclude")
def conclude_group(engagement_id: str,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = svc.conclude_group_engagement(db, engagement_id=engagement_id,
                                           actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/group-mentorships/{engagement_id}/extension", status_code=201)
def request_extension(engagement_id: str, payload: s.ExtensionRequest,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = svc.request_extension(db, engagement_id=engagement_id,
                                   actor_id=current_user.id, new_end=payload.new_end)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/group-mentorships/{engagement_id}/no-show")
def report_no_show(engagement_id: str,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = svc.report_no_show(db, engagement_id=engagement_id,
                                actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "no_show": row.no_show}


@router.get("/group-mentorships")
def list_group_mentorships(group_id: str | None = None, status: str | None = None,
                           current_user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    rows = svc.list_group_engagements(db, group_id=group_id,
                                      user_id=None if group_id else current_user.id,
                                      status=status)
    return [
        {"id": r.id, "group_id": r.group_id, "mentor_profile_id": r.mentor_profile_id,
         "mode": r.mode, "status": r.status, "starts_at": r.starts_at,
         "ends_at": r.ends_at, "extension_count": r.extension_count}
        for r in rows
    ]


# ============================================================================
# Sessions
# ============================================================================

@router.post("/mentorship-sessions", status_code=201)
def propose_session(payload: s.SessionPropose,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = svc.propose_session(db, actor_id=current_user.id, **payload.model_dump())
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-sessions/{session_id}/confirm")
def confirm_session(session_id: str,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = svc.confirm_session(db, session_id=session_id, actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-sessions/{session_id}/reschedule")
def reschedule_session(session_id: str, payload: s.SessionReschedule,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = svc.reschedule_session(
            db, session_id=session_id, actor_id=current_user.id,
            scheduled_at=payload.scheduled_at, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "scheduled_at": row.scheduled_at}


@router.post("/mentorship-sessions/{session_id}/cancel")
def cancel_session(session_id: str, payload: s.ReasonRequest,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = svc.cancel_session(db, session_id=session_id,
                                 actor_id=current_user.id, reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-sessions/{session_id}/conduct")
def conduct_session(session_id: str, payload: s.SessionConduct,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = svc.mark_session_conducted(
            db, session_id=session_id, actor_id=current_user.id,
            notes=payload.notes, follow_up_items=payload.follow_up_items)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-sessions/{session_id}/complete")
def complete_session(session_id: str,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = svc.complete_session(db, session_id=session_id,
                                   actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-sessions/{session_id}/missed")
def miss_session(session_id: str, note: str | None = None,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = svc.mark_session_missed(db, session_id=session_id,
                                      actor_id=current_user.id, note=note)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/mentorship-sessions")
def list_sessions(relationship_id: str | None = None,
                  group_engagement_id: str | None = None,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        rows = svc.list_sessions(
            db, relationship_id=relationship_id,
            group_engagement_id=group_engagement_id, viewer_id=current_user.id)
    except MentorError as e:
        _err(e)
    return [
        {"id": r.id, "title": r.title, "status": r.status, "mode": r.mode,
         "scheduled_at": r.scheduled_at, "duration_minutes": r.duration_minutes}
        for r in rows
    ]


@router.get("/mentorship-sessions/{session_id}/notes")
def session_notes(session_id: str, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        return svc.session_notes(db, session_id=session_id, actor_id=current_user.id)
    except MentorError as e:
        _err(e)


# ============================================================================
# Goals
# ============================================================================

@router.post("/mentorship-goals", status_code=201)
def propose_goal(payload: s.GoalPropose,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = svc.propose_goal(db, actor_id=current_user.id, **payload.model_dump())
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-goals/{goal_id}/confirm")
def confirm_goal(goal_id: str, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = svc.confirm_goal(db, goal_id=goal_id, actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-goals/{goal_id}/progress")
def update_progress(goal_id: str, payload: s.GoalProgress,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = svc.update_goal_progress(
            db, goal_id=goal_id, actor_id=current_user.id,
            progress_percent=payload.progress_percent)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "progress_percent": row.progress_percent}


@router.post("/mentorship-goals/{goal_id}/achieve")
def achieve_goal(goal_id: str, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = svc.mark_goal_achieved(db, goal_id=goal_id, actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship-milestones/{milestone_id}/complete")
def complete_milestone(milestone_id: str, payload: s.MilestoneComplete,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = svc.complete_goal_milestone(
            db, milestone_id=milestone_id, actor_id=current_user.id,
            evidence=payload.evidence)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/mentorship-goals")
def list_goals(relationship_id: str | None = None,
               group_engagement_id: str | None = None,
               current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    try:
        return svc.list_goals(
            db, relationship_id=relationship_id,
            group_engagement_id=group_engagement_id, viewer_id=current_user.id)
    except MentorError as e:
        _err(e)


@router.post("/mentorship-goals/system/flag-overdue")
def flag_overdue(current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return {"flagged": svc.flag_overdue_goals(db)}


# ============================================================================
# Feedback + evaluation
# ============================================================================

@router.post("/mentorship-feedback", status_code=201)
def submit_feedback(payload: s.FeedbackSubmit,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = fb_svc.submit_feedback(db, author_id=current_user.id, **payload.model_dump())
    except MentorError as e:
        _err(e)
    return {"id": row.id, "direction": row.direction,
            "overall_rating": float(row.overall_rating) if row.overall_rating is not None else None}


@router.get("/mentorships/{relationship_id}/feedback")
def list_feedback(relationship_id: str,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        return fb_svc.list_feedback(db, relationship_id=relationship_id,
                                    viewer_id=current_user.id)
    except MentorError as e:
        _err(e)


@router.get("/mentors/{mentor_profile_id}/feedback-summary")
def feedback_summary(mentor_profile_id: str,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return fb_svc.feedback_aggregate(db, mentor_profile_id=mentor_profile_id)


@router.post("/mentor-evaluations/system/schedule")
def schedule_evaluations(current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    if not profile_svc._is_mentorship_admin(db, current_user.id):
        raise HTTPException(403, "Mentorship administration required.")
    return {"scheduled": fb_svc.schedule_evaluations(db)}


@router.post("/mentors/{mentor_profile_id}/evaluations", status_code=201)
def trigger_evaluation(mentor_profile_id: str, payload: s.ReasonRequest,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = fb_svc.trigger_evaluation(
            db, mentor_profile_id=mentor_profile_id, actor_id=current_user.id,
            reason=payload.reason)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentor-evaluations/{evaluation_id}/record")
def record_evaluation(evaluation_id: str, payload: s.EvaluationRecord,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = fb_svc.record_evaluation(
            db, evaluation_id=evaluation_id, actor_id=current_user.id,
            area_scores=payload.area_scores, feedback_summary=payload.feedback_summary,
            outcome=payload.outcome, evaluator_notes=payload.evaluator_notes)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status,
            "overall_score": float(row.overall_score) if row.overall_score is not None else None}


@router.post("/mentor-evaluations/{evaluation_id}/respond")
def respond_evaluation(evaluation_id: str, payload: s.EvaluationResponse,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = fb_svc.respond_to_evaluation(
            db, evaluation_id=evaluation_id, actor_id=current_user.id,
            response=payload.response)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentor-evaluations/{evaluation_id}/finalize")
def finalize_evaluation(evaluation_id: str,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = fb_svc.finalize_evaluation(db, evaluation_id=evaluation_id,
                                        actor_id=current_user.id)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "outcome": row.outcome}


@router.get("/mentor-evaluations")
def list_evaluations(mentor_profile_id: str | None = None, mine: bool = False,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return fb_svc.list_evaluations(db, mentor_profile_id=mentor_profile_id,
                                   viewer_id=current_user.id, mine=mine)


@router.post("/mentor-evaluations/{evaluation_id}/appeal", status_code=201)
def appeal_evaluation(evaluation_id: str, payload: s.AppealCreate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = fb_svc.appeal_evaluation(
            db, evaluation_id=evaluation_id, actor_id=current_user.id,
            reason=payload.reason, panel=payload.panel)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentor-evaluation-appeals/{appeal_id}/decide")
def decide_appeal(appeal_id: str, payload: s.AppealDecide,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = fb_svc.decide_appeal(
            db, appeal_id=appeal_id, actor_id=current_user.id,
            outcome=payload.outcome, notes=payload.notes)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "outcome": row.outcome}


# ============================================================================
# Analytics, moderation, gate
# ============================================================================

@router.get("/mentorship/analytics")
def analytics(institution_id: str | None = None,
              current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    return fb_svc.programme_analytics(db, institution_id=institution_id)


@router.get("/mentorship/access")
def mentee_access(current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return fb_svc.mentee_access(db, user_id=current_user.id)


@router.get("/mentors/{mentor_profile_id}/ai-economy")
def mentor_ai_economy(mentor_profile_id: str,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        return fb_svc.mentor_ai_economy(db, mentor_profile_id=mentor_profile_id)
    except MentorError as e:
        _err(e)


@router.post("/mentorship/moderation/report")
def report_misconduct(payload: s.MisconductReport,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        return fb_svc.route_misconduct_report(
            db, reporter_id=current_user.id, relationship_id=payload.relationship_id,
            summary=payload.summary, content_excerpt=payload.content_excerpt)
    except MentorError as e:
        _err(e)


@router.post("/mentorship/investigations", status_code=201)
def open_investigation(payload: s.InvestigationOpen,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = cert_svc.open_investigation(db, actor_id=current_user.id,
                                         **payload.model_dump())
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/mentorship/investigations/{investigation_id}/access")
def access_content(investigation_id: str, payload: s.InvestigationAccess,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = cert_svc.access_private_content(
            db, investigation_id=investigation_id, actor_id=current_user.id,
            justification=payload.justification)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "content_accessed": row.content_accessed,
            "parties_notified_at": row.parties_notified_at}


@router.post("/mentorship/investigations/{investigation_id}/resolve")
def resolve_investigation(investigation_id: str, payload: s.InvestigationResolve,
                          current_user: User = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    try:
        row = cert_svc.resolve_investigation(
            db, investigation_id=investigation_id, actor_id=current_user.id,
            outcome=payload.outcome, notes=payload.notes,
            mentor_action=payload.mentor_action)
    except MentorError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "outcome": row.outcome}
