"""
Governance, participation, conference, analytics and provider endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.event import Event
from app.models.user import User
from app.schemas.event_governance import (
    ConferenceSessionCreate,
    EligibilityAudienceResponse,
    EligibilityEvaluateResponse,
    EligibilityRuleCreate,
    EligibilityRuleListResponse,
    EligibilityRuleRow,
    HostingQuoteResponse,
    ParticipantMessageCreate,
    ParticipantMessageListResponse,
    ParticipantMessageRow,
    RegionApprovalDecision,
    RegionApprovalListResponse,
    RegionApprovalRow,
    ReminderListResponse,
    ReminderRow,
)
from app.schemas.event_meeting import (
    HostingChargeListResponse,
    HostingChargeRow,
    MeetingCreateRequest,
    MeetingCreateResponse,
    ProviderMeetingResponse,
    RecordingConsentRequest,
    RecordingConsentRow,
    RecordingGovernanceResponse,
)
from app.services import event_analytics_service as analytics_svc
from app.services import event_approval_service as appr_svc
from app.services import event_conference_service as conf_svc
from app.services import event_consent_service as consent_svc
from app.services import event_eligibility_service as elig_svc
from app.services import event_hosting_service as hosting_svc
from app.services import event_participation_service as part_svc
from app.services import event_provider_service as provider_svc
from app.services import event_reminder_service as rem_svc
from app.services.event_analytics_service import EventAnalyticsError
from app.services.event_approval_service import EventApprovalError
from app.services.event_conference_service import EventConferenceError
from app.services.event_consent_service import EventConsentError
from app.services.event_eligibility_service import EventEligibilityError
from app.services.event_hosting_service import EventHostingError
from app.services.event_participation_service import EventParticipationError
from app.services.event_provider_service import EventProviderError


router = APIRouter(tags=["Events — Governance"])


def _err(e):
    raise HTTPException(
        status_code=getattr(e, "status_code", 400),
        detail=getattr(e, "message", str(e)),
    )


def _require_super_admin(db: Session, user_id: str) -> None:
    from app.services.role_service import resolve_user_permissions
    roles, _ = resolve_user_permissions(db, user_id)
    if "super_admin" not in (roles or []):
        raise HTTPException(403, "Super Admin only.")


# ============================================================================
# Eligibility
# ============================================================================

@router.post(
    "/events/{event_id}/eligibility-rules",
    response_model=EligibilityRuleRow, status_code=201,
)
def create_eligibility_rule(
    event_id: str,
    payload: EligibilityRuleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return elig_svc.add_rule(
            db, event_id=event_id,
            rule_type=payload.rule_type,
            rule_ref_id=payload.rule_ref_id,
            rule_value=payload.rule_value,
            is_required=payload.is_required,
            description=payload.description,
        )
    except EventEligibilityError as e:
        _err(e)


@router.get(
    "/events/{event_id}/eligibility-rules",
    response_model=EligibilityRuleListResponse,
)
def list_eligibility_rules(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = elig_svc.list_rules(db, event_id=event_id)
    return EligibilityRuleListResponse(
        rules=[EligibilityRuleRow.model_validate(r) for r in rows],
    )


@router.delete("/eligibility-rules/{rule_id}")
def delete_eligibility_rule(
    rule_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        elig_svc.delete_rule(db, rule_id=rule_id)
    except EventEligibilityError as e:
        _err(e)
    return {"deleted": True}


@router.get(
    "/events/{event_id}/eligibility/me",
    response_model=EligibilityEvaluateResponse,
)
def evaluate_my_eligibility(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return elig_svc.evaluate(db, event=event_id, user_id=current_user.id)


@router.get(
    "/events/{event_id}/eligibility/audience",
    response_model=EligibilityAudienceResponse,
)
def eligibility_audience(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.event_notification_service import resolve_audience

    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(404, "Event not found.")
    in_scope = resolve_audience(db, event, audience="scope")
    eligible = elig_svc.filter_eligible(db, event=event, user_ids=in_scope)
    return EligibilityAudienceResponse(
        event_id=event_id,
        in_scope=len(in_scope),
        eligible=len(eligible),
        excluded=len(in_scope) - len(eligible),
    )


# ============================================================================
# Participant-directed messages
# ============================================================================

@router.post(
    "/events/{event_id}/messages",
    response_model=ParticipantMessageRow, status_code=201,
)
def send_participant_message(
    event_id: str,
    payload: ParticipantMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Send a message to the event's audience. The recipient list is never
    returned; only the count reached.
    """
    try:
        return part_svc.send_message(
            db, event_id=event_id, sender_id=current_user.id,
            subject=payload.subject, body=payload.body,
            audience=payload.audience,
        )
    except EventParticipationError as e:
        _err(e)


@router.get(
    "/events/{event_id}/messages",
    response_model=ParticipantMessageListResponse,
)
def list_participant_messages(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = part_svc.list_messages(
        db, event_id=event_id, sender_id=current_user.id,
    )
    return ParticipantMessageListResponse(
        messages=[ParticipantMessageRow.model_validate(r) for r in rows],
    )


@router.get("/messages/me", response_model=ParticipantMessageListResponse)
def my_participant_messages(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = part_svc.list_my_messages(db, user_id=current_user.id)
    return ParticipantMessageListResponse(
        messages=[ParticipantMessageRow.model_validate(r) for r in rows],
    )


# ============================================================================
# Reminders
# ============================================================================

@router.post("/events/{event_id}/reminders/schedule")
def schedule_reminders(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(404, "Event not found.")
    if event.publisher_id != current_user.id:
        _require_super_admin(db, current_user.id)
    n = rem_svc.schedule_event_reminders(db, event=event)
    return {"scheduled": n}


@router.get(
    "/events/{event_id}/reminders", response_model=ReminderListResponse,
)
def list_event_reminders(
    event_id: str,
    status: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = rem_svc.list_reminders(db, event_id=event_id, status=status)
    return ReminderListResponse(
        reminders=[ReminderRow.model_validate(r) for r in rows],
    )


@router.post("/admin/deliver-reminders")
def deliver_reminders(
    batch_size: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_super_admin(db, current_user.id)
    return rem_svc.deliver_due_reminders(db, batch_size=batch_size)


# ============================================================================
# Per-region national approval
# ============================================================================

@router.get(
    "/events/{event_id}/region-approvals",
    response_model=RegionApprovalListResponse,
)
def list_region_approvals(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    summary = appr_svc.region_decisions_summary(db, event_id=event_id)
    rows = appr_svc.list_region_approvals(db, event_id=event_id)
    return RegionApprovalListResponse(
        event_id=event_id,
        total_regions=summary["total_regions"],
        pending=summary["pending"],
        approved=summary["approved"],
        rejected=summary["rejected"],
        visible_region_ids=summary["visible_region_ids"],
        approvals=[RegionApprovalRow.model_validate(r) for r in rows],
    )


@router.post(
    "/events/{event_id}/region-approvals/{region_id}",
    response_model=RegionApprovalRow,
)
def decide_region_approval(
    event_id: str,
    region_id: str,
    payload: RegionApprovalDecision,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        appr_svc.decide_region_approval(
            db, event_id=event_id, region_id=region_id,
            approver_id=current_user.id, approve=payload.approve,
            reason=payload.reason,
        )
    except EventApprovalError as e:
        _err(e)
    from app.models.event_governance import EventNationalRegionApproval

    row = (
        db.query(EventNationalRegionApproval)
        .filter(
            EventNationalRegionApproval.event_id == event_id,
            EventNationalRegionApproval.region_id == region_id,
        )
        .first()
    )
    return RegionApprovalRow.model_validate(row)


# ============================================================================
# Conference
# ============================================================================

@router.post("/events/{event_id}/conference")
def mark_conference(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(404, "Event not found.")
    if event.publisher_id != current_user.id:
        _require_super_admin(db, current_user.id)
    try:
        conf_svc.mark_as_conference(db, event_id=event_id)
    except EventConferenceError as e:
        _err(e)
    return {"event_id": event_id, "is_conference": True}


@router.post("/events/{event_id}/sessions", status_code=201)
def add_conference_session(
    event_id: str,
    payload: ConferenceSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        session = conf_svc.add_session(
            db, conference_id=event_id, actor_id=current_user.id, data=payload,
        )
    except EventConferenceError as e:
        _err(e)
    return {"id": session.id, "status": session.status,
            "track_name": session.track_name}


@router.get("/events/{event_id}/programme")
def conference_programme(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return conf_svc.programme(db, conference_id=event_id)
    except EventConferenceError as e:
        _err(e)


# ============================================================================
# Analytics
# ============================================================================

@router.get("/events/{event_id}/analytics")
def event_analytics(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return analytics_svc.event_overview(db, event_id=event_id)
    except EventAnalyticsError as e:
        _err(e)


@router.get("/analytics/dashboard")
def analytics_dashboard(
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_svc.publisher_dashboard(
        db, publisher_id=current_user.id, limit=limit,
    )


# ============================================================================
# Meeting provider integration + hosting
# ============================================================================

@router.get("/hosting/quote", response_model=HostingQuoteResponse)
def hosting_quote(
    provider: str = Query(...),
    duration_minutes: int = Query(..., ge=1, le=1440),
    current_user: User = Depends(get_current_user),
):
    try:
        return hosting_svc.quote(
            provider=provider, duration_minutes=duration_minutes,
        )
    except EventHostingError as e:
        _err(e)


@router.post("/meetings", response_model=MeetingCreateResponse, status_code=201)
def create_meeting(
    payload: MeetingCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a meeting through the selected provider on the organiser's
    behalf. BYO providers are free; a Jitsi room is charged per session.
    """
    if bool(payload.event_id) == bool(payload.class_id):
        raise HTTPException(
            400, "Provide exactly one of event_id or class_id.",
        )

    try:
        meeting = provider_svc.create_meeting(
            db,
            provider=payload.provider,
            topic=payload.topic,
            starts_at=payload.starts_at,
            duration_minutes=payload.duration_minutes,
            owner_id=current_user.id,
            event_id=payload.event_id,
            class_id=payload.class_id,
            allow_local_fallback=payload.allow_local_fallback,
        )
    except EventProviderError as e:
        _err(e)

    # Bind the created meeting back to its session.
    if payload.class_id:
        from app.models.event_class import EventClass
        event_class = (
            db.query(EventClass).filter(EventClass.id == payload.class_id).first()
        )
        if event_class:
            event_class.virtual_link = meeting.join_url
            event_class.meeting_provider = meeting.provider
            event_class.meeting_id = meeting.provider_meeting_id
    elif payload.event_id:
        event = db.query(Event).filter(Event.id == payload.event_id).first()
        if event:
            event.virtual_link = meeting.join_url
            event.meeting_provider = meeting.provider
            event.meeting_id = meeting.provider_meeting_id
    db.commit()

    charge_kshs = 0
    if payload.charge_hosting:
        try:
            charge = hosting_svc.charge_session(
                db,
                session_type="class" if payload.class_id else "event",
                session_id=payload.class_id or payload.event_id,
                provider=meeting.provider,
                duration_minutes=payload.duration_minutes,
                charged_to_id=current_user.id,
            )
            charge_kshs = charge.amount_kshs if charge else 0
        except EventHostingError as e:
            _err(e)

    return MeetingCreateResponse(
        meeting=ProviderMeetingResponse.model_validate(meeting),
        join_url=meeting.join_url,
        provider=meeting.provider,
        hosting_charge_kshs=charge_kshs,
        local_fallback=bool(
            (meeting.provider_payload or {}).get("local_fallback")
        ),
    )


@router.get(
    "/events/{event_id}/hosting-charges",
    response_model=HostingChargeListResponse,
)
def list_hosting_charges(
    event_id: str,
    session_type: str = Query("event"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = hosting_svc.list_charges(
        db, session_type=session_type, session_id=event_id,
    )
    return HostingChargeListResponse(
        charges=[HostingChargeRow.model_validate(r) for r in rows],
    )


# ============================================================================
# Recording consent governance
# ============================================================================

@router.post(
    "/events/{event_id}/recording-consent",
    response_model=RecordingConsentRow,
)
def grant_recording_consent(
    event_id: str,
    payload: RecordingConsentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return consent_svc.grant_recording_consent(
            db, event_id=event_id, user_id=current_user.id,
            retention_days=payload.retention_days,
        )
    except EventConsentError as e:
        _err(e)


@router.post(
    "/events/{event_id}/recording-consent/revoke",
    response_model=RecordingConsentRow,
)
def revoke_recording_consent(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return consent_svc.revoke_recording_consent(
            db, event_id=event_id, user_id=current_user.id,
        )
    except EventConsentError as e:
        _err(e)


@router.get(
    "/events/{event_id}/recording-governance",
    response_model=RecordingGovernanceResponse,
)
def recording_governance(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return consent_svc.recording_governance(db, event_id=event_id)
    except EventConsentError as e:
        _err(e)
