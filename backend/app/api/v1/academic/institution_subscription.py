"""Super Administrator institution-subscription endpoints.

Granting an institution subscription lets every student enrolled there use the
platform's subscription-gated features without an individual or group
subscription. Only a Super Administrator may grant or revoke.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user, require_super_admin,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.institution_subscription import (
    InstitutionEntitlementResponse,
    InstitutionSubscriptionGrant,
    InstitutionSubscriptionResponse,
    InstitutionSubscriptionRevoke,
)
from app.services.institution_subscription_service import (
    InstitutionSubscriptionError,
    grant_subscription,
    institution_entitlement,
    list_subscriptions,
    revoke_subscription,
    student_entitlement,
    get_latest_subscription,
)
from app.services.jurisdiction_service import user_has_jurisdiction

router = APIRouter(prefix="/institutions", tags=["Institution Subscriptions"])


def _err(exc: InstitutionSubscriptionError):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


def _ip(request: Request) -> str | None:
    if request.headers.get("x-forwarded-for"):
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    return request.client.host if request.client else None


@router.get(
    "/me/entitlement",
    response_model=InstitutionEntitlementResponse,
    summary="Current user's institution entitlement",
)
def my_entitlement(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """A student sees whether their institution covers them."""
    return student_entitlement(db, current_user.id)


@router.get(
    "/{institution_id}/subscription",
    response_model=InstitutionSubscriptionResponse,
    summary="Read the current institution subscription",
)
def read_subscription(
    institution_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.role_service import resolve_user_permissions

    roles, _ = resolve_user_permissions(db, current_user.id)
    if "super_admin" not in roles and not user_has_jurisdiction(
        db, current_user.id, "institution", institution_id,
    ):
        raise HTTPException(
            status_code=403,
            detail="You do not have jurisdiction over this institution.",
        )

    subscription = get_latest_subscription(db, institution_id)
    if subscription is None:
        raise HTTPException(
            status_code=404,
            detail="This institution has no subscription.",
        )
    return subscription


@router.get(
    "/{institution_id}/subscriptions",
    response_model=list[InstitutionSubscriptionResponse],
    summary="Institution subscription history (Super Admin)",
)
def read_subscription_history(
    institution_id: str,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    return list_subscriptions(db, institution_id)


@router.get(
    "/{institution_id}/entitlement",
    response_model=InstitutionEntitlementResponse,
    summary="Resolved entitlement for an institution",
)
def read_entitlement(
    institution_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.role_service import resolve_user_permissions

    roles, _ = resolve_user_permissions(db, current_user.id)
    if "super_admin" not in roles and not user_has_jurisdiction(
        db, current_user.id, "institution", institution_id,
    ):
        raise HTTPException(
            status_code=403,
            detail="You do not have jurisdiction over this institution.",
        )
    return institution_entitlement(db, institution_id)


@router.post(
    "/{institution_id}/subscription",
    response_model=InstitutionSubscriptionResponse,
    status_code=201,
    summary="Grant institution-wide access (Super Admin)",
)
def create_subscription(
    institution_id: str,
    payload: InstitutionSubscriptionGrant,
    request: Request,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    try:
        return grant_subscription(
            db,
            institution_id=institution_id,
            granted_by=current_user.id,
            plan_type=payload.plan_type,
            period_start=payload.period_start,
            period_end=payload.period_end,
            seats=payload.seats,
            reference=payload.reference,
            notes=payload.notes,
            ip_address=_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except InstitutionSubscriptionError as exc:
        _err(exc)


@router.delete(
    "/{institution_id}/subscription",
    response_model=InstitutionSubscriptionResponse,
    summary="Revoke institution-wide access (Super Admin)",
)
def delete_subscription(
    institution_id: str,
    payload: InstitutionSubscriptionRevoke,
    request: Request,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    try:
        return revoke_subscription(
            db,
            institution_id=institution_id,
            revoked_by=current_user.id,
            reason=payload.reason,
            ip_address=_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except InstitutionSubscriptionError as exc:
        _err(exc)
