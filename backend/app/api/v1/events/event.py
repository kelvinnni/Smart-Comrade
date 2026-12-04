"""
Event endpoints — Events module.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.event import (
    EventCreate,
    EventUpdate,
    EventCancelRequest,
    EventResponse,
    EventListItem,
    EventListResponse,
    EventApprovalDecision,
    EventApprovalResponse,
    EventApprovalHistoryItem,
    EventApprovalHistoryListResponse,
    EventPendingApprovalItem,
    EventPendingApprovalListResponse,
    EventJoinResponse,
    AttendanceListResponse,
    AttendanceRow,
    MyAttendanceResponse,
    QuestionCreate,
    QuestionAnswer,
    QuestionRow,
    QuestionListResponse,
    PollCreate,
    PollVoteRequest,
    PollResultResponse,
    PollSummary,
    PollListResponse,
    RecordingRow,
    RecordingListResponse,
    RecordingPublicationUpdate,
)
from app.services import event_service as ev_svc
from app.services import event_approval_service as appr_svc
from app.services import event_attendance_service as att_svc
from app.services import event_qa_service as qa_svc
from app.services import event_poll_service as poll_svc
from app.services import event_recording_service as rec_svc


router = APIRouter(tags=["Events"])


def _err(e):
    raise HTTPException(
        status_code=getattr(e, "status_code", 400),
        detail=getattr(e, "message", str(e)),
    )


# ============================================================================
# CRUD
# ============================================================================

@router.post("/events", response_model=EventResponse, status_code=201)
def create_event(
    payload: EventCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return ev_svc.create_event(
            db, publisher_id=current_user.id, data=payload,
        )
    except ev_svc.EventError as e:
        _err(e)


@router.get("/events", response_model=EventListResponse)
def list_events(
    scope_type: str | None = Query(None),
    scope_ref_id: str | None = Query(None),
    event_type: str | None = Query(None),
    listing_type: str | None = Query(None),
    include_past: bool = Query(False),
    limit: int = Query(50, ge=1, le=100),
    cursor: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = ev_svc.list_events(
            db,
            scope_type=scope_type, scope_ref_id=scope_ref_id,
            event_type=event_type, listing_type=listing_type,
            include_past=include_past, limit=limit, cursor=cursor,
        )
    except ev_svc.EventError as e:
        _err(e)

    items = [EventListItem.model_validate(e) for e in result["events"]]
    return EventListResponse(
        events=items,
        next_cursor=result["next_cursor"],
        has_more=result["has_more"],
    )


@router.get("/events/mine", response_model=EventListResponse)
def list_my_events(
    limit: int = Query(50, ge=1, le=100),
    cursor: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = ev_svc.list_my_events(
            db, publisher_id=current_user.id,
            limit=limit, cursor=cursor,
        )
    except ev_svc.EventError as e:
        _err(e)

    items = [EventListItem.model_validate(e) for e in result["events"]]
    return EventListResponse(
        events=items,
        next_cursor=result["next_cursor"],
        has_more=result["has_more"],
    )


@router.get(
    "/events/pending-approval",
    response_model=EventPendingApprovalListResponse,
)
def list_pending_approval(
    limit: int = Query(50, ge=1, le=100),
    cursor: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # NOTE: declared before /events/{event_id} so the static path is not
    # swallowed by the dynamic one.
    try:
        result = appr_svc.list_pending_for_approver(
            db, approver_id=current_user.id,
            limit=limit, cursor=cursor,
        )
    except appr_svc.EventApprovalError as e:
        _err(e)

    items = []
    for approval, event_row in result["approvals"]:
        items.append(EventPendingApprovalItem(
            approval_id=approval.id,
            event_id=event_row.id,
            submitter_id=approval.submitter_id,
            submitted_at=approval.submitted_at,
            resubmission_count=approval.resubmission_count,
            event_title=event_row.title,
            event_type=event_row.event_type,
            listing_type=event_row.listing_type,
            scope_type=event_row.scope_type,
            scope_ref_id=event_row.scope_ref_id,
            starts_at=event_row.starts_at,
        ))

    return EventPendingApprovalListResponse(
        approvals=items,
        next_cursor=result["next_cursor"],
        has_more=result["has_more"],
    )


@router.get("/events/{event_id}", response_model=EventResponse)
def get_event(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return ev_svc.get_event(db, event_id)
    except ev_svc.EventError as e:
        _err(e)


@router.patch("/events/{event_id}", response_model=EventResponse)
def update_event(
    event_id: str,
    payload: EventUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return ev_svc.update_event(
            db, event_id=event_id,
            actor_id=current_user.id, data=payload,
        )
    except ev_svc.EventError as e:
        _err(e)


@router.post("/events/{event_id}/cancel", response_model=EventResponse)
def cancel_event(
    event_id: str,
    payload: EventCancelRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return ev_svc.cancel_event(
            db, event_id=event_id,
            actor_id=current_user.id, reason=payload.reason,
        )
    except ev_svc.EventError as e:
        _err(e)


# ============================================================================
# Approval
# ============================================================================

@router.get(
    "/events/{event_id}/approval",
    response_model=EventApprovalResponse,
)
def get_event_approval(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return appr_svc.get_current_approval(db, event_id=event_id)
    except appr_svc.EventApprovalError as e:
        _err(e)


@router.get(
    "/events/{event_id}/history",
    response_model=EventApprovalHistoryListResponse,
)
def get_event_history(
    event_id: str,
    limit: int = Query(200, ge=1, le=500),
    cursor: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = appr_svc.list_history(
            db, event_id=event_id, limit=limit, cursor=cursor,
        )
    except appr_svc.EventApprovalError as e:
        _err(e)
    return EventApprovalHistoryListResponse(
        history=[
            EventApprovalHistoryItem.model_validate(h)
            for h in result["history"]
        ],
        next_cursor=result["next_cursor"],
        has_more=result["has_more"],
    )


@router.post("/events/{event_id}/approval", response_model=EventResponse)
def decide_approval(
    event_id: str,
    payload: EventApprovalDecision,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return appr_svc.decide_approval(
            db, event_id=event_id,
            approver_id=current_user.id,
            approve=payload.approve,
            reason=payload.reason,
        )
    except appr_svc.EventApprovalError as e:
        _err(e)


@router.post("/events/{event_id}/withdraw", response_model=EventResponse)
def withdraw_submission(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return appr_svc.withdraw_submission(
            db, event_id=event_id, actor_id=current_user.id,
        )
    except appr_svc.EventApprovalError as e:
        _err(e)


@router.post("/events/{event_id}/resubmit", response_model=EventResponse)
def resubmit_event(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return appr_svc.resubmit(
            db, event_id=event_id, actor_id=current_user.id,
        )
    except appr_svc.EventApprovalError as e:
        _err(e)


# ============================================================================
# Join + capacity
# ============================================================================

@router.post("/events/{event_id}/join", response_model=EventJoinResponse)
def join_event(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        event = ev_svc.get_event(db, event_id)
    except ev_svc.EventError as e:
        _err(e)

    if event.status != "published":
        raise HTTPException(409, "Event is not open for joining.")

    current = att_svc.count_attendees(db, event_id=event_id)

    if event.max_participants is not None and current >= event.max_participants:
        try:
            from app.services import event_notification_service as notif_svc
            notif_svc.notify_capacity_reached(db, event)
        except Exception:
            pass
        raise HTTPException(409, "Event has reached capacity.")

    if not event.virtual_link:
        raise HTTPException(409, "No meeting link configured for this event.")

    return EventJoinResponse(
        join_url=event.virtual_link,
        provider=event.meeting_provider,
        capacity=event.max_participants,
        current_attendees=current,
    )


# ============================================================================
# Attendance
# ============================================================================

@router.get(
    "/events/{event_id}/attendance",
    response_model=AttendanceListResponse,
)
def list_event_attendance(
    event_id: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = att_svc.list_attendance(
        db, event_id=event_id, limit=limit, offset=offset,
    )
    return AttendanceListResponse(
        attendance=[AttendanceRow.model_validate(r) for r in rows],
        total=att_svc.count_attendees(db, event_id=event_id),
    )


@router.get(
    "/events/{event_id}/attendance/me",
    response_model=MyAttendanceResponse,
)
def my_attendance(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = att_svc.get_my_attendance(
        db, event_id=event_id, user_id=current_user.id,
    )
    if not row:
        return MyAttendanceResponse(attended=False)
    return MyAttendanceResponse(
        attended=True,
        total_duration_seconds=row.total_duration_seconds,
        session_count=row.session_count,
        classification=row.classification,
        first_joined_at=row.first_joined_at,
        last_left_at=row.last_left_at,
    )


# ============================================================================
# Q&A
# ============================================================================

@router.post("/events/{event_id}/questions", status_code=201)
def create_question(
    event_id: str,
    payload: QuestionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        q = qa_svc.submit_question(
            db, event_id=event_id,
            author_id=current_user.id, body=payload.body,
        )
    except ev_svc.EventError as e:
        _err(e)
    return {"id": q.id, "body": q.body, "upvote_count": q.upvote_count}


@router.get(
    "/events/{event_id}/questions",
    response_model=QuestionListResponse,
)
def list_questions(
    event_id: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = qa_svc.list_questions(
        db, event_id=event_id, limit=limit, offset=offset,
    )
    return QuestionListResponse(
        questions=[QuestionRow.model_validate(q) for q in rows],
    )


@router.post("/questions/{question_id}/upvote")
def upvote_question(
    question_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        q = qa_svc.upvote_question(
            db, question_id=question_id, user_id=current_user.id,
        )
    except ev_svc.EventError as e:
        _err(e)
    return {"id": q.id, "upvote_count": q.upvote_count}


@router.post("/questions/{question_id}/answer")
def answer_question(
    question_id: str,
    payload: QuestionAnswer,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        q = qa_svc.answer_question(
            db, question_id=question_id,
            answerer_id=current_user.id,
            answer_body=payload.body,
        )
    except ev_svc.EventError as e:
        _err(e)
    return {"id": q.id, "is_answered": q.is_answered}


# ============================================================================
# Polls
# ============================================================================

@router.post("/events/{event_id}/polls", status_code=201)
def create_poll(
    event_id: str,
    payload: PollCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        p = poll_svc.create_poll(
            db, event_id=event_id, creator_id=current_user.id,
            question=payload.question,
            options=payload.options,
            is_anonymous=payload.is_anonymous,
        )
    except ev_svc.EventError as e:
        _err(e)
    return {"id": p.id, "question": p.question, "status": p.status}


@router.get(
    "/events/{event_id}/polls",
    response_model=PollListResponse,
)
def list_polls(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = poll_svc.list_polls(db, event_id=event_id)
    return PollListResponse(
        polls=[PollSummary.model_validate(p) for p in rows],
    )


@router.post("/polls/{poll_id}/vote")
def vote_in_poll(
    poll_id: str,
    payload: PollVoteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        poll_svc.vote(
            db, poll_id=poll_id,
            option_id=payload.option_id,
            user_id=current_user.id,
        )
    except ev_svc.EventError as e:
        _err(e)
    return {"voted": True}


@router.get(
    "/polls/{poll_id}/results",
    response_model=PollResultResponse,
)
def poll_results(
    poll_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return poll_svc.get_results(db, poll_id=poll_id)
    except ev_svc.EventError as e:
        _err(e)


@router.post("/polls/{poll_id}/close")
def close_poll(
    poll_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        p = poll_svc.close_poll(db, poll_id=poll_id)
    except ev_svc.EventError as e:
        _err(e)
    return {"id": p.id, "status": p.status}


# ============================================================================
# Recordings
# ============================================================================

@router.get(
    "/events/{event_id}/recordings",
    response_model=RecordingListResponse,
)
def list_recordings(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = rec_svc.list_recordings(db, event_id=event_id)
    return RecordingListResponse(
        recordings=[RecordingRow.model_validate(r) for r in rows],
    )


@router.patch("/recordings/{recording_id}")
def update_recording_publication(
    recording_id: str,
    payload: RecordingPublicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        r = rec_svc.set_publication(
            db, recording_id=recording_id,
            publication=payload.publication,
        )
    except ev_svc.EventError as e:
        _err(e)
    return {"id": r.id, "publication": r.publication}


# ============================================================================
# Admin: expire sweep
# ============================================================================

@router.post("/events/expire-stale")
def expire_stale(
    batch_size: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.role_service import resolve_user_permissions
    roles, _ = resolve_user_permissions(db, current_user.id)
    if "super_admin" not in roles:
        raise HTTPException(status_code=403, detail="Super Admin only.")
    n = ev_svc.expire_stale_events(db, batch_size=batch_size)
    return {"expired_or_archived": n}