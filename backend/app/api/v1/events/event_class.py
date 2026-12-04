"""
Class-face endpoints — the teaching side of the Events module.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.event_class import EventClass, UnitInstructorAssignment
from app.models.user import User
from app.schemas.event_class import (
    ClassAttendanceListResponse,
    ClassAttendanceRow,
    ClassCancelRequest,
    ClassCreate,
    ClassJoinResponse,
    ClassRescheduleRequest,
    ClassResponse,
    ConflictRow,
    ConsentResponse,
    ConsentShareRequest,
    LecturerAttendanceResponse,
)
from app.services import event_class_service as class_svc
from app.services import event_consent_service as consent_svc
from app.services.event_class_service import EventClassError
from app.services.event_consent_service import EventConsentError


router = APIRouter(tags=["Events — Classes"])


def _err(e):
    raise HTTPException(
        status_code=getattr(e, "status_code", 400),
        detail=getattr(e, "message", str(e)),
    )


# ============================================================================
# Unit instructor assignments
# ============================================================================

@router.post("/units/{unit_id}/instructors", status_code=201)
def assign_unit_instructor(
    unit_id: str,
    lecturer_id: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Record a lecturer as the instructor of a unit. This is the second
    gate the class face relies on; without it a lecturer's class runs in
    Seminar Mode.
    """
    from app.services.role_service import resolve_user_permissions

    roles, _ = resolve_user_permissions(db, current_user.id)
    if not ({"institution_admin", "super_admin"} & set(roles or [])):
        raise HTTPException(403, "Institution admin only.")

    lecturer = db.query(User).filter(User.id == lecturer_id).first()
    if not lecturer or lecturer.user_type != "lecturer":
        raise HTTPException(404, "Lecturer not found.")

    try:
        institution_id = class_svc.unit_institution_id(db, unit_id)
    except EventClassError as e:
        _err(e)

    existing = (
        db.query(UnitInstructorAssignment)
        .filter(
            UnitInstructorAssignment.unit_id == unit_id,
            UnitInstructorAssignment.lecturer_id == lecturer_id,
        )
        .first()
    )
    if existing:
        existing.status = "active"
        existing.ended_at = None
        existing.assigned_by = current_user.id
    else:
        db.add(UnitInstructorAssignment(
            unit_id=unit_id,
            lecturer_id=lecturer_id,
            institution_id=institution_id,
            status="active",
            assigned_by=current_user.id,
        ))
    db.commit()
    return {"unit_id": unit_id, "lecturer_id": lecturer_id, "status": "active"}


# ============================================================================
# Classes
# ============================================================================

@router.post("/classes", response_model=ClassResponse, status_code=201)
def create_class(
    payload: ClassCreate,
    emergency: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return class_svc.create_class(
            db, lecturer_id=current_user.id, data=payload, emergency=emergency,
        )
    except EventClassError as e:
        _err(e)


@router.get("/classes", response_model=list[ClassResponse])
def list_classes(
    unit_id: str | None = Query(None),
    mine: bool = Query(False),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(EventClass)
    if unit_id:
        q = q.filter(EventClass.unit_id == unit_id)
    if mine:
        q = q.filter(EventClass.lecturer_id == current_user.id)
    return q.order_by(EventClass.starts_at.asc()).limit(limit).all()


@router.get("/classes/{class_id}", response_model=ClassResponse)
def get_class(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event_class = (
        db.query(EventClass).filter(EventClass.id == class_id).first()
    )
    if not event_class:
        raise HTTPException(404, "Class not found.")
    return event_class


@router.patch("/classes/{class_id}/reschedule", response_model=ClassResponse)
def reschedule_class(
    class_id: str,
    payload: ClassRescheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return class_svc.reschedule_class(
            db,
            class_id=class_id,
            lecturer_id=current_user.id,
            starts_at=payload.starts_at,
            ends_at=payload.ends_at,
            reason=payload.reason,
            emergency=payload.emergency,
        )
    except EventClassError as e:
        _err(e)


@router.post("/classes/{class_id}/cancel", response_model=ClassResponse)
def cancel_class(
    class_id: str,
    payload: ClassCancelRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return class_svc.cancel_class(
            db, class_id=class_id, lecturer_id=current_user.id,
            reason=payload.reason,
        )
    except EventClassError as e:
        _err(e)


# ============================================================================
# Join window
# ============================================================================

@router.post("/classes/{class_id}/join", response_model=ClassJoinResponse)
def join_class(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event_class = (
        db.query(EventClass).filter(EventClass.id == class_id).first()
    )
    if not event_class:
        raise HTTPException(404, "Class not found.")
    if event_class.status == "cancelled":
        raise HTTPException(409, "This class has been cancelled.")

    disposition = class_svc.join_disposition(event_class)
    if disposition == "not_open":
        raise HTTPException(409, "The join window has not opened yet.")

    window = class_svc.join_window(event_class)

    if event_class.virtual_link:
        try:
            class_svc.record_class_join(
                db, class_id=class_id, user_id=current_user.id,
                via_platform=True,
            )
            consent_svc.ensure_class_consents(db, event_class=event_class)
        except EventClassError as e:
            _err(e)

    return ClassJoinResponse(
        class_id=class_id,
        join_url=event_class.virtual_link,
        provider=event_class.meeting_provider,
        disposition=disposition,
        opens_at=window["opens_at"],
        closes_at=window["closes_at"],
        consent_mode=event_class.consent_mode,
        attendance_visibility=(
            "full" if event_class.consent_mode == "unit_instructor"
            else "count_only"
        ),
    )


@router.post("/classes/{class_id}/leave")
def leave_class(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        attendance = class_svc.record_class_leave(
            db, class_id=class_id, user_id=current_user.id,
        )
    except EventClassError as e:
        _err(e)
    return {
        "classification": attendance.classification,
        "total_duration_seconds": attendance.total_duration_seconds,
    }


# ============================================================================
# Attendance + consent bridge
# ============================================================================

@router.get(
    "/classes/{class_id}/attendance",
    response_model=ClassAttendanceListResponse,
)
def list_class_attendance(
    class_id: str,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = class_svc.list_class_attendance(
        db, class_id=class_id, limit=limit, offset=offset,
    )
    return ClassAttendanceListResponse(
        class_id=class_id,
        attendance=[ClassAttendanceRow.model_validate(r) for r in rows],
        total=len(rows),
    )


@router.get(
    "/classes/{class_id}/attendance/view",
    response_model=LecturerAttendanceResponse,
)
def lecturer_attendance_view(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    What the lecturer may see. Unit Instructor Mode returns identities;
    Seminar Mode returns counts plus only the fields students opted in.
    """
    try:
        return consent_svc.lecturer_attendance_view(
            db, class_id=class_id, lecturer_id=current_user.id,
        )
    except EventConsentError as e:
        _err(e)


@router.get("/classes/{class_id}/conflicts", response_model=list[ConflictRow])
def list_conflicts(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.event_class import ClassScheduleConflict

    rows = (
        db.query(ClassScheduleConflict)
        .filter(ClassScheduleConflict.class_id == class_id)
        .order_by(ClassScheduleConflict.created_at.desc())
        .all()
    )
    return [ConflictRow.model_validate(r) for r in rows]


@router.post(
    "/classes/{class_id}/consent", response_model=ConsentResponse,
)
def share_consent(
    class_id: str,
    payload: ConsentShareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return consent_svc.share_consent(
            db,
            class_id=class_id,
            student_id=current_user.id,
            share_name=payload.share_name,
            share_email=payload.share_email,
            share_registration_number=payload.share_registration_number,
            institutional_reason=payload.institutional_reason,
        )
    except EventConsentError as e:
        _err(e)


@router.post(
    "/classes/{class_id}/consent/revoke", response_model=ConsentResponse,
)
def revoke_consent(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return consent_svc.revoke_consent(
            db, class_id=class_id, student_id=current_user.id,
        )
    except EventConsentError as e:
        _err(e)


@router.get("/classes/consents/me", response_model=list[ConsentResponse])
def my_consents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return consent_svc.list_my_consents(db, student_id=current_user.id)
