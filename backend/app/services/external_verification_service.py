"""
Module 013 — external user onboarding, preview mode and verification.

Ten external user types, each a distinct role with its own verification
requirements. Preview mode is the single confirmed rule: an unverified
user may tour the showcase and edit their own profile, and nothing else.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.pwa_external import (
    EXTERNAL_USER_TYPES, REVERIFICATION_INTERVALS_MONTHS, VERIFICATION_STATES,
    ExternalUser, ExternalVerificationDocument, ExternalVerificationReview,
)
from app.services import external_notification_service as enotify
from app.services.role_service import resolve_user_permissions


class ExternalError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Role capability matrix (§2.2)
CAPABILITIES: dict[str, set[str]] = {
    "lecturer": {"browse", "contributor_request", "opportunity", "mentorship",
                 "evaluator", "supervisor"},
    "senior_lecturer": {"browse", "contributor_request", "opportunity", "mentorship",
                        "evaluator", "supervisor"},
    "alumni": {"browse", "contributor_request", "opportunity", "mentorship"},
    "specialist": {"browse", "contributor_request", "opportunity", "mentorship",
                   "evaluator", "supervisor"},
    "researcher": {"browse", "contributor_request", "opportunity", "mentorship",
                   "evaluator", "supervisor"},
    "industry_professional": {"browse", "contributor_request", "sponsor_request",
                              "opportunity", "mentorship", "evaluator"},
    "investor": {"browse", "sponsor_request", "opportunity"},
    "organization": {"browse", "sponsor_request", "opportunity"},
    "mentor": {"browse", "contributor_request", "opportunity", "mentorship",
               "supervisor"},
    "community_representative": {"browse", "contributor_request", "opportunity",
                                 "submit_problem"},
}

REQUIRED_DOCUMENTS: dict[str, list[str]] = {
    "lecturer": ["institutional_email", "referee"],
    "senior_lecturer": ["institutional_email", "senior_referee"],
    "alumni": ["alumni_record", "id"],
    "specialist": ["credentials", "reference"],
    "researcher": ["institutional_affiliation"],
    "industry_professional": ["employment_letter", "id"],
    "investor": ["org_registration", "kyc", "financial_standing"],
    "organization": ["registration", "kyc", "representative_id"],
    "mentor": ["certification", "experience", "referee"],
    "community_representative": ["community_authorization"],
}

APPROVAL_AUTHORITY: dict[str, list[str]] = {
    "lecturer": ["institution", "platform"],
    "senior_lecturer": ["institution", "platform"],
    "alumni": ["platform"],
    "specialist": ["platform", "specialist_panel"],
    "researcher": ["institution", "platform"],
    "industry_professional": ["platform"],
    "investor": ["platform", "compliance"],
    "organization": ["platform", "compliance"],
    "mentor": ["platform", "mentorship"],
    "community_representative": ["platform", "regional_admin"],
}

# Fields an unverified user may change in preview mode (§3.3)
PREVIEW_EDITABLE_FIELDS = (
    "full_name", "profile_image_url", "organization_name", "role_in_organization",
    "expertise_areas", "bio", "phone", "website", "location",
)


# ============================================================================
# Onboarding
# ============================================================================

def register_external_user(
    db: Session, *, external_user_type: str, email: str, full_name: str,
    user_id: str | None = None,
) -> ExternalUser:
    if external_user_type not in EXTERNAL_USER_TYPES:
        raise ExternalError(f"Unknown external user type '{external_user_type}'.", 400)
    existing = db.query(ExternalUser).filter(
        ExternalUser.email == email.lower()).first()
    if existing:
        raise ExternalError("An external account already exists for that email.", 409)

    row = ExternalUser(
        user_id=user_id, external_user_type=external_user_type,
        email=email.lower(), full_name=full_name,
        verification_status="unverified", profile_visibility="public",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    enotify.emit(
        db, external_user_id=row.id, event_key="external.registered",
        subject="Welcome — verify your account to unlock engagement",
        body="You can browse the showcase and complete your profile while your "
             "verification is reviewed.",
    )
    return row


def mark_email_verified(db: Session, *, external_user_id: str) -> ExternalUser:
    row = _require(db, external_user_id)
    row.email_verified = True
    if row.verification_status == "unverified":
        row.verification_status = "unverified"   # stays preview until documents submitted
    db.commit()
    db.refresh(row)
    enotify.emit(
        db, external_user_id=row.id, event_key="external.email_verified",
        subject="Email verified", body="Submit your verification documents to continue.",
    )
    return row


# ============================================================================
# Profile editing in preview mode
# ============================================================================

def update_profile(
    db: Session, *, external_user_id: str, changes: dict, enforce_preview: bool = False,
    editor_is_admin: bool = False,
) -> ExternalUser:
    row = _require(db, external_user_id)

    if row.verification_status in ("rejected", "revoked"):
        raise ExternalError("This account cannot be edited.", 403)
    if row.verification_status == "suspended" and not editor_is_admin:
        raise ExternalError("Suspended accounts are read-only.", 403)

    if not editor_is_admin:
        _enforce_profile_edit_rate(db, row)

    if enforce_preview or row.verification_status != "approved":
        allowed = set(PREVIEW_EDITABLE_FIELDS)
        forbidden = set(changes) - allowed
        if forbidden:
            raise ExternalError(
                f"In preview mode you cannot change: {sorted(forbidden)}. "
                "Email changes require re-verification and user type changes "
                "require a new verification.", 403)

    for field, value in changes.items():
        if value is None:
            continue
        if not hasattr(row, field):
            raise ExternalError(f"Unknown profile field '{field}'.", 400)
        setattr(row, field, value)

    row.profile_edits_today = (row.profile_edits_today or 0) + 1
    row.last_profile_edit_at = _now()
    db.commit()
    db.refresh(row)
    return row


def _enforce_profile_edit_rate(db: Session, row: ExternalUser) -> None:
    now = _now()
    if row.last_profile_edit_at is None or row.last_profile_edit_at.date() != now.date():
        row.profile_edits_today = 0
        db.commit()
    if (row.profile_edits_today or 0) >= 5:
        raise ExternalError("Profile update limit reached (5 per day).", 429)


# ============================================================================
# Verification
# ============================================================================

def submit_verification(
    db: Session, *, external_user_id: str, documents: list[dict],
) -> dict:
    row = _require(db, external_user_id)
    if row.verification_status in ("approved", "revoked", "rejected"):
        raise ExternalError(
            f"This account is '{row.verification_status}' and cannot submit verification.", 409)

    required = set(REQUIRED_DOCUMENTS.get(row.external_user_type, []))
    provided = {d.get("doc_type") for d in documents}
    missing = required - provided
    if missing:
        raise ExternalError(f"Missing required documents: {sorted(missing)}.", 400)

    checks = {
        "email_domain_format": _check_email_domain(row.email),
        "documents_present": len(documents) >= len(required),
        "duplicate_account": _duplicate_check(db, row),
        "basic_validity": all(d.get("file_url") or d.get("reference_value") for d in documents),
    }

    for doc in documents:
        existing = (
            db.query(ExternalVerificationDocument)
            .filter(
                ExternalVerificationDocument.external_user_id == row.id,
                ExternalVerificationDocument.doc_type == doc.get("doc_type"),
            )
            .first()
        )
        if existing:
            existing.file_url = doc.get("file_url") or existing.file_url
            existing.reference_value = doc.get("reference_value")
            existing.status = "submitted"
        else:
            db.add(ExternalVerificationDocument(
                external_user_id=row.id, doc_type=doc.get("doc_type", "unknown"),
                file_url=doc.get("file_url"), reference_value=doc.get("reference_value"),
                status="submitted",
            ))

    row.verification_status = "pending"
    db.commit()
    db.refresh(row)

    reviewers = _approval_reviewers(db, row.external_user_type)
    enotify.notify_users(
        db, user_ids=reviewers, event_key="external.verification_submitted",
        subject=f"External verification submitted ({row.external_user_type})",
        body=f"{row.full_name} ({row.email}) is awaiting review.",
    )
    return {
        "external_user_id": row.id,
        "verification_status": row.verification_status,
        "automated_checks": checks,
        "reviewers_required": APPROVAL_AUTHORITY.get(row.external_user_type, ["platform"]),
        "preview_mode": True,
    }


def _check_email_domain(email: str) -> bool:
    if "@" not in email:
        return False
    domain = email.split("@", 1)[1]
    return "." in domain and len(domain) > 3


def _duplicate_check(db: Session, row: ExternalUser) -> bool:
    same_name = db.query(ExternalUser).filter(
        ExternalUser.full_name == row.full_name,
        ExternalUser.id != row.id,
        ExternalUser.verification_status == "approved",
    ).count()
    return same_name == 0


def _approval_reviewers(db: Session, external_user_type: str) -> list[str]:
    authorities = APPROVAL_AUTHORITY.get(external_user_type, ["platform"])
    roles: tuple[str, ...] = ()
    if "platform" in authorities:
        roles = ("platform_admin", "super_admin")
    if "compliance" in authorities:
        roles = roles + ("compliance_officer",)
    if "regional_admin" in authorities:
        roles = roles + ("regional_admin",)
    from app.services.notification_service import users_with_roles

    return users_with_roles(db, roles) if roles else []


def review_verification(
    db: Session, *, external_user_id: str, actor_id: str, decision: str,
    reason: str | None = None, reviewer_role: str = "platform",
) -> ExternalVerificationReview:
    """
    decision: approve | reject | request_more_info.
    Writes an immutable verification record (§3.6).
    """
    row = _require(db, external_user_id)
    if decision not in ("approve", "reject", "request_more_info"):
        raise ExternalError("Decision must be approve|reject|request_more_info.", 400)
    if row.verification_status in ("revoked",):
        raise ExternalError("A revoked account cannot be re-reviewed here.", 409)

    documents = [
        {"doc_type": d.doc_type, "status": d.status, "file_url": d.file_url}
        for d in db.query(ExternalVerificationDocument).filter(
            ExternalVerificationDocument.external_user_id == row.id).all()
    ]

    expires_at = None
    if decision == "approve":
        months = REVERIFICATION_INTERVALS_MONTHS.get(row.external_user_type)
        if months:
            expires_at = _now() + timedelta(days=30 * months)
        row.verification_status = "approved"
        row.rejection_reason = None
        row.verification_expires_at = expires_at
    elif decision == "reject":
        row.verification_status = "rejected"
        row.rejection_reason = reason
    else:
        row.verification_status = "pending"

    record = ExternalVerificationReview(
        external_user_id=row.id, user_type=row.external_user_type,
        documents=documents, reviewers=[actor_id], reviewer_id=actor_id,
        reviewer_role=reviewer_role, decision=decision, decision_reason=reason,
        verification_expires_at=expires_at,
        review_timeline=[{"at": _now().isoformat(), "actor": actor_id,
                          "decision": decision}],
        automated_checks={"email_domain_format": _check_email_domain(row.email)},
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    key = {
        "approve": "external.verification_approved",
        "reject": "external.verification_rejected",
        "request_more_info": "external.verification_more_info",
    }[decision]
    enotify.emit(
        db, external_user_id=row.id, event_key=key,
        subject={
            "approve": "Your account is verified",
            "reject": "Your verification was rejected",
            "request_more_info": "More information is needed",
        }[decision],
        body=reason or "You now have full access to the platform."
        if decision == "approve" else reason,
        force_send=True,
    )
    return record


def trigger_reverification(
    db: Session, *, external_user_id: str, actor_id: str, reason: str,
) -> ExternalUser:
    """V1 supports manual re-verification triggered by the platform (§3.4)."""
    if not _is_platform_admin(db, actor_id):
        raise ExternalError("Platform administration required.", 403)
    row = _require(db, external_user_id)
    row.verification_status = "pending"
    db.commit()
    db.refresh(row)
    enotify.emit(
        db, external_user_id=row.id, event_key="external.reverification_required",
        subject="Please re-submit your verification", body=reason, force_send=True,
    )
    return row


def expire_reverifications(db: Session) -> int:
    now = _now()
    rows = (
        db.query(ExternalUser)
        .filter(
            ExternalUser.verification_status == "approved",
            ExternalUser.verification_expires_at.isnot(None),
            ExternalUser.verification_expires_at <= now,
        )
        .all()
    )
    for row in rows:
        row.verification_status = "pending"
        enotify.emit(
            db, external_user_id=row.id, event_key="external.reverification_required",
            subject="Your verification has expired",
            body="Please re-submit your documents to keep full access.",
            force_send=True,
        )
    if rows:
        db.commit()
    return len(rows)


# ============================================================================
# Access control helpers
# ============================================================================

def capabilities(db: Session, external_user: ExternalUser) -> dict:
    base = CAPABILITIES.get(external_user.external_user_type, {"browse"})
    state = external_user.verification_status
    if state != "approved":
        base = {"browse", "edit_profile", "submit_verification"}
    return {
        "verification_status": state,
        "preview_mode": state != "approved",
        "can_login": state not in ("rejected", "revoked"),
        "capabilities": sorted(base),
    }


def require_verified(db: Session, external_user_id: str) -> ExternalUser:
    row = _require(db, external_user_id)
    if row.verification_status != "approved":
        raise ExternalError(
            "Your account is not verified. Only browsing and profile editing are "
            "available in preview mode.", 403)
    return row


def require_capability(
    db: Session, external_user_id: str, capability: str,
) -> ExternalUser:
    row = require_verified(db, external_user_id)
    if capability not in CAPABILITIES.get(row.external_user_type, set()):
        raise ExternalError(
            f"Your user type ({row.external_user_type}) cannot do this.", 403)
    return row


def get_by_user(db: Session, user_id: str) -> ExternalUser | None:
    return db.query(ExternalUser).filter(ExternalUser.user_id == user_id).first()


def get(db: Session, external_user_id: str) -> ExternalUser:
    return _require(db, external_user_id)


def _is_platform_admin(db: Session, user_id: str) -> bool:
    roles, _ = resolve_user_permissions(db, user_id)
    return bool({"super_admin", "platform_admin"} & set(roles or []))


def _require(db: Session, external_user_id: str) -> ExternalUser:
    row = db.query(ExternalUser).filter(ExternalUser.id == external_user_id).first()
    if not row:
        raise ExternalError("External user not found.", 404)
    return row
