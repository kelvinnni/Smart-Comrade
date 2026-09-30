"""
Module 008 — mentor profiles, archetype classification, the
cross-institution directory and matching.

Two-dimensional competency scoring drives archetype classification, which
is a *matching attribute* only — it never feeds the mentor's own
competence profile.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.academic import Institution
from app.models.mentorship import (
    ARCHETYPES, DEFAULT_MENTEE_CAP, MENTORSHIP_TYPES,
    MentorAvailabilitySlot, MentorMatchRequest, MentorProfile,
    MentorshipRelationship,
)
from app.models.user import User
from app.services import mentorship_notification_service as mnotify
from app.services.role_service import resolve_user_permissions


class MentorError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Archetype classification
# ============================================================================

def classify_archetype(theory: str, practical: str) -> str:
    """
    Derive the archetype from the two independent competency dimensions.
    (Module 008 §3.2.)
    """
    if theory not in ("developing", "competent", "advanced"):
        raise MentorError("theory_competency must be developing|competent|advanced.", 400)
    if practical not in ("developing", "competent", "advanced"):
        raise MentorError("practical_competency must be developing|competent|advanced.", 400)

    if theory == "advanced" and practical == "developing":
        return "theory_dominant"
    if theory == "developing" and practical == "advanced":
        return "practical_dominant"
    if theory == "advanced" and practical == "advanced":
        return "all_rounder"
    if theory == "competent" and practical == "competent":
        return "balanced"
    # Mixed developing/competent combinations resolve to the stronger side.
    if theory == "advanced" or (theory == "competent" and practical == "developing"):
        return "theory_dominant"
    if practical == "advanced" or (practical == "competent" and theory == "developing"):
        return "practical_dominant"
    return "balanced"


def set_competency(
    db: Session, *, mentor_profile_id: str, actor_id: str, theory: str,
    practical: str, reason: str | None = None,
) -> MentorProfile:
    row = _require_profile(db, mentor_profile_id)
    _assert_mentorship_admin(db, actor_id, mentor=row)
    row.theory_competency = theory
    row.practical_competency = practical
    row.archetype = classify_archetype(theory, practical)
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Mentor Profile Service
# ============================================================================

def create_internal_profile(
    db: Session, *, actor_id: str, user_id: str, display_name: str,
    expertise_fields: list | None = None, domains: list | None = None,
    mentorship_types: list | None = None, headline: str | None = None,
    bio: str | None = None, theory: str = "competent", practical: str = "competent",
    max_mentees: int = DEFAULT_MENTEE_CAP,
) -> MentorProfile:
    if not _is_mentorship_admin(db, actor_id):
        raise MentorError("Only mentorship administration may create internal mentors.", 403)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise MentorError("User not found.", 404)
    if user.user_type not in ("student", "solo_learner"):
        raise MentorError("Internal mentors must be enrolled students.", 400)

    if db.query(MentorProfile).filter(MentorProfile.user_id == user_id).first():
        raise MentorError("That student already has a mentor profile.", 409)

    _validate_types(mentorship_types)
    institution_name = None
    if getattr(user, "institution_id", None):
        inst = db.query(Institution).filter(Institution.id == user.institution_id).first()
        institution_name = inst.name if inst else None

    row = MentorProfile(
        user_id=user_id, category="internal", display_name=display_name,
        headline=headline, bio=bio, institution_id=getattr(user, "institution_id", None),
        institution_name=institution_name, expertise_fields=expertise_fields or [],
        domains=domains or [], mentorship_types=mentorship_types or [],
        archetype=classify_archetype(theory, practical),
        theory_competency=theory, practical_competency=practical,
        max_mentees=max_mentees, certification_status="candidate",
        is_directory_listed=False,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def register_external_profile(
    db: Session, *, actor_id: str, external_user_id: str, display_name: str,
    headline: str | None = None, bio: str | None = None,
    expertise_fields: list | None = None, domains: list | None = None,
    mentorship_types: list | None = None, limitations: str | None = None,
    experience_summary: str | None = None, availability: str | None = None,
    theory: str = "competent", practical: str = "competent",
    institution_name: str | None = None,
) -> MentorProfile:
    """
    PWA registration for an external mentor. Created in ``candidate``
    state; administrative approval activates it (§5.3).
    """
    if not db.query(User).filter(User.id == actor_id).first():
        raise MentorError("Actor not found.", 404)
    if db.query(MentorProfile).filter(
        MentorProfile.external_user_id == external_user_id
    ).first():
        raise MentorError("That external user already has a mentor profile.", 409)

    _validate_types(mentorship_types)
    row = MentorProfile(
        external_user_id=external_user_id, category="external",
        display_name=display_name, headline=headline, bio=bio,
        institution_name=institution_name,
        expertise_fields=expertise_fields or [], domains=domains or [],
        mentorship_types=mentorship_types or [], limitations=limitations,
        experience_summary=experience_summary, availability=availability,
        archetype=classify_archetype(theory, practical),
        theory_competency=theory, practical_competency=practical,
        max_mentees=DEFAULT_MENTEE_CAP, certification_status="candidate",
        is_directory_listed=False,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def approve_external_profile(
    db: Session, *, mentor_profile_id: str, actor_id: str,
    approved: bool = True, reason: str | None = None,
) -> MentorProfile:
    row = _require_profile(db, mentor_profile_id)
    if row.category != "external":
        raise MentorError("Only external mentor profiles require approval.", 409)
    if not _is_mentorship_admin(db, actor_id):
        raise MentorError("Only mentorship administration may approve external mentors.", 403)

    row.approved_by = actor_id
    row.approved_at = _now()
    if approved:
        row.certification_status = "certified"
        row.certification_granted_at = row.approved_at
        row.certification_expires_at = row.approved_at + timedelta(days=365)
        row.evaluation_due_at = row.certification_expires_at
        row.is_directory_listed = True
        mnotify.emit(
            db, user_id=row.user_id, external_user_id=row.external_user_id,
            event_key="mentorship.external.approved",
            subject="Your mentor profile is approved",
            body="You are now listed in the platform mentor directory.",
        )
    else:
        row.certification_status = "revoked"
        row.revoked_reason = reason
    db.commit()
    db.refresh(row)
    return row


def update_profile(
    db: Session, *, mentor_profile_id: str, actor_id: str, changes: dict,
) -> MentorProfile:
    row = _require_profile(db, mentor_profile_id)
    _assert_self_or_admin(db, actor_id, row)

    for field in ("display_name", "headline", "bio", "availability", "timezone",
                  "domains", "limitations", "experience_summary", "is_directory_listed"):
        if field in changes and changes[field] is not None:
            setattr(row, field, changes[field])
    if "expertise_fields" in changes and changes["expertise_fields"] is not None:
        row.expertise_fields = changes["expertise_fields"]
    if "mentorship_types" in changes and changes["mentorship_types"] is not None:
        _validate_types(changes["mentorship_types"])
        row.mentorship_types = changes["mentorship_types"]
    if "max_mentees" in changes and changes["max_mentees"] is not None:
        if changes["max_mentees"] < row.current_load:
            raise MentorError(
                "The cap cannot be lowered below the mentor's current load.", 409)
        row.max_mentees = changes["max_mentees"]
    db.commit()
    db.refresh(row)
    return row


def set_availability(
    db: Session, *, mentor_profile_id: str, actor_id: str, slots: list[dict],
) -> list[MentorAvailabilitySlot]:
    row = _require_profile(db, mentor_profile_id)
    _assert_self_or_admin(db, actor_id, row)

    db.query(MentorAvailabilitySlot).filter(
        MentorAvailabilitySlot.mentor_profile_id == row.id).delete()
    created: list[MentorAvailabilitySlot] = []
    for slot in slots:
        day = int(slot.get("day_of_week", 0))
        if not 0 <= day <= 6:
            raise MentorError("day_of_week must be 0-6.", 400)
        created.append(MentorAvailabilitySlot(
            mentor_profile_id=row.id, day_of_week=day,
            start_time=slot.get("start_time", "08:00"),
            end_time=slot.get("end_time", "17:00"),
            slot_type=slot.get("slot_type", "open"),
        ))
    if created:
        db.add_all(created)
    db.commit()
    return created


def get_profile(db: Session, mentor_profile_id: str) -> MentorProfile:
    return _require_profile(db, mentor_profile_id)


def profile_for_user(db: Session, user_id: str) -> MentorProfile | None:
    return db.query(MentorProfile).filter(MentorProfile.user_id == user_id).first()


# ============================================================================
# Mentor Directory Service — cross-institution search and filtering
# ============================================================================

def browse_directory(
    db: Session, *, field: str | None = None, expertise: str | None = None,
    archetype: str | None = None, availability: str | None = None,
    category: str | None = None, institution_id: str | None = None,
    mentorship_type: str | None = None, domain: str | None = None,
    search: str | None = None, limit: int = 50, offset: int = 0,
) -> list[dict]:
    """
    The directory is cross-institution by default: institution affiliation
    is display context, never a boundary (§17.5).
    """
    q = db.query(MentorProfile).filter(
        MentorProfile.is_directory_listed.is_(True),
        MentorProfile.certification_status == "certified",
    )
    if archetype:
        if archetype not in ARCHETYPES:
            raise MentorError(f"Unknown archetype '{archetype}'.", 400)
        q = q.filter(MentorProfile.archetype == archetype)
    if category:
        q = q.filter(MentorProfile.category == category)
    if availability:
        q = q.filter(MentorProfile.availability == availability)
    if institution_id:
        q = q.filter(MentorProfile.institution_id == institution_id)
    if search:
        like = f"%{search}%"
        q = q.filter(MentorProfile.display_name.ilike(like))

    rows = q.order_by(MentorProfile.average_rating.desc().nullslast(),
                      MentorProfile.created_at.asc()).limit(limit + 60).offset(offset).all()

    out: list[dict] = []
    for row in rows:
        if field and field not in (row.expertise_fields or []):
            continue
        if expertise and expertise not in (row.expertise_fields or []):
            continue
        if domain and domain not in (row.domains or []):
            continue
        if mentorship_type and mentorship_type not in (row.mentorship_types or []):
            continue
        if row.current_load >= row.max_mentees:
            continue
        out.append(profile_public_view(db, row))
        if len(out) >= limit:
            break
    return out


def profile_public_view(db: Session, row: MentorProfile) -> dict:
    active = db.query(MentorshipRelationship).filter(
        MentorshipRelationship.mentor_profile_id == row.id,
        MentorshipRelationship.status == "active",
    ).count()
    return {
        "mentor_profile_id": row.id,
        "display_name": row.display_name,
        "category": row.category,
        "headline": row.headline,
        "bio": row.bio,
        "institution_name": row.institution_name,
        "expertise_fields": row.expertise_fields or [],
        "domains": row.domains or [],
        "mentorship_types": row.mentorship_types or [],
        "limitations": row.limitations,
        "archetype": row.archetype,
        "availability": row.availability,
        "average_rating": float(row.average_rating) if row.average_rating is not None else None,
        "capacity": {
            "max_mentees": row.max_mentees,
            "current_load": row.current_load,
            "open_slots": max(0, row.max_mentees - row.current_load),
        },
        "active_mentorships": active,
    }


# ============================================================================
# Mentor Matching Service
# ============================================================================

def create_match_request(
    db: Session, *, mentee_id: str, need_profile: str | None = None,
    mentorship_type: str | None = None, archetype_preference: str | None = None,
    expertise_needed: list | None = None, group_id: str | None = None,
    directed_by: str | None = None, directed_reason: str | None = None,
) -> MentorMatchRequest:
    if archetype_preference and archetype_preference not in ARCHETYPES:
        raise MentorError(f"Unknown archetype '{archetype_preference}'.", 400)
    if mentorship_type and mentorship_type not in MENTORSHIP_TYPES:
        raise MentorError(f"Unknown mentorship type '{mentorship_type}'.", 400)

    row = MentorMatchRequest(
        mentee_id=mentee_id, group_id=group_id, mentorship_type=mentorship_type,
        need_profile=need_profile, archetype_preference=archetype_preference,
        expertise_needed=expertise_needed or [], directed_by=directed_by,
        directed_reason=directed_reason, status="open",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    row.suggestions = suggest_matches(db, request_id=row.id)
    db.commit()
    db.refresh(row)
    return row


def suggest_matches(db: Session, *, request_id: str, limit: int = 8) -> list[dict]:
    """
    AI-assisted candidate generation. The AI (or, without a pass, a
    deterministic scorer) produces candidates — the student decides.
    """
    request = db.query(MentorMatchRequest).filter(MentorMatchRequest.id == request_id).first()
    if not request:
        raise MentorError("Match request not found.", 404)

    candidates = browse_directory(db, mentorship_type=request.mentorship_type, limit=100)
    needs = [w for w in (request.need_profile or "").lower().split() if len(w) > 3]

    scored: list[dict] = []
    for candidate in candidates:
        score = 0.0
        if request.archetype_preference and candidate["archetype"] == request.archetype_preference:
            score += 3.0
        for expertise in request.expertise_needed or []:
            if expertise in candidate["expertise_fields"]:
                score += 2.0
        if request.mentorship_type and request.mentorship_type in candidate["mentorship_types"]:
            score += 1.5
        haystack = " ".join([
            candidate["display_name"] or "",
            " ".join(candidate["expertise_fields"]),
            " ".join(candidate["domains"]),
            candidate["headline"] or "",
        ]).lower()
        score += sum(0.5 for word in needs if word in haystack)
        score += 0.2 * candidate["capacity"]["open_slots"]
        if candidate["average_rating"] is not None:
            score += 0.3 * candidate["average_rating"]
        if score > 0:
            entry = dict(candidate)
            entry["match_score"] = round(score, 2)
            entry["match_reasons"] = _reasons(request, candidate)
            scored.append(entry)

    scored.sort(key=lambda c: c["match_score"], reverse=True)
    return scored[:limit]


def _reasons(request: MentorMatchRequest, candidate: dict) -> list[str]:
    reasons: list[str] = []
    if request.archetype_preference and candidate["archetype"] == request.archetype_preference:
        reasons.append(f"Archetype matches your preference ({candidate['archetype']}).")
    overlap = set(request.expertise_needed or []) & set(candidate["expertise_fields"])
    if overlap:
        reasons.append(f"Expertise overlap: {', '.join(sorted(overlap))}.")
    if request.mentorship_type and request.mentorship_type in candidate["mentorship_types"]:
        reasons.append(f"Offers {request.mentorship_type} mentorship.")
    if candidate["capacity"]["open_slots"] == 0:
        reasons.append("Currently at capacity — you may need to wait.")
    return reasons


def decide_match_request(
    db: Session, *, request_id: str, actor_id: str, mentor_profile_id: str,
) -> MentorMatchRequest:
    request = db.query(MentorMatchRequest).filter(MentorMatchRequest.id == request_id).first()
    if not request:
        raise MentorError("Match request not found.", 404)
    if request.mentee_id != actor_id and not _is_mentorship_admin(db, actor_id):
        raise MentorError("This request belongs to another student.", 403)
    _require_profile(db, mentor_profile_id)
    request.status = "matched"
    db.commit()
    db.refresh(request)
    return request


# ============================================================================
# Helpers
# ============================================================================

def _validate_types(types: list | None) -> None:
    for t in types or []:
        if t not in MENTORSHIP_TYPES:
            raise MentorError(f"Unknown mentorship type '{t}'.", 400)


def _require_profile(db: Session, mentor_profile_id: str) -> MentorProfile:
    row = db.query(MentorProfile).filter(MentorProfile.id == mentor_profile_id).first()
    if not row:
        raise MentorError("Mentor profile not found.", 404)
    return row


def _is_mentorship_admin(db: Session, user_id: str) -> bool:
    roles, _ = resolve_user_permissions(db, user_id)
    roles = set(roles or [])
    return bool({"super_admin", "platform_admin", "institution_admin",
                 "mentorship_admin"} & roles)


def _assert_mentorship_admin(db: Session, actor_id: str, mentor: MentorProfile | None = None) -> None:
    if _is_mentorship_admin(db, actor_id):
        return
    raise MentorError("Mentorship administration required.", 403)


def _assert_self_or_admin(db: Session, actor_id: str, mentor: MentorProfile) -> None:
    if mentor.user_id == actor_id:
        return
    _assert_mentorship_admin(db, actor_id, mentor)
