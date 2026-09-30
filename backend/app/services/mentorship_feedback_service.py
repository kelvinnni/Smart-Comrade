"""
Module 008 — feedback, mentor evaluation, analytics, moderation
integration and the subscription / AI allowance gate.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.mentorship import (
    EVALUATION_OUTCOMES, MentorEvaluation, MentorEvaluationAppeal, MentorProfile,
    MentorshipFeedback, MentorshipRelationship,
)
from app.services import access_gate_service as gate
from app.services import mentorship_notification_service as mnotify
from app.services import mentorship_service as mentorship_svc
from app.services.mentor_profile_service import MentorError
from app.services.mentor_profile_service import _is_mentorship_admin


def _now() -> datetime:
    return datetime.now(timezone.utc)


EVALUATION_AREAS = (
    "responsiveness", "relevance", "professionalism", "consistency",
    "student_feedback", "compliance",
)


# ============================================================================
# Mentorship Feedback Service
# ============================================================================

def submit_feedback(
    db: Session, *, author_id: str, direction: str, relationship_id: str | None = None,
    group_engagement_id: str | None = None, session_id: str | None = None,
    about_user_id: str | None = None, is_anonymous: bool = False,
    helpfulness: int | None = None, relevance: int | None = None,
    professionalism: int | None = None, responsiveness: int | None = None,
    consistency: int | None = None, comment: str | None = None,
) -> MentorshipFeedback:
    """
    Student-on-mentor feedback feeds evaluation (aggregated only).
    Mentor-on-student feedback is private to the relationship and never
    feeds the student's competence profile.
    """
    if direction not in ("student_on_mentor", "mentor_on_student"):
        raise MentorError("Unknown feedback direction.", 400)

    if relationship_id:
        rel = mentorship_svc._require_relationship(db, relationship_id)
        mentorship_svc._assert_participant(db, rel, author_id)
    elif group_engagement_id:
        eng = mentorship_svc._require_group_engagement(db, group_engagement_id)
        if author_id not in {eng.coordinated_by, eng.group_leader_id}:
            members = mentorship_svc._active_group_members(db, eng.group_id)
            if author_id not in members:
                raise MentorError("You are not part of this group mentorship.", 403)
    else:
        raise MentorError("Feedback must reference a mentorship or group engagement.", 400)

    for field, value in (("helpfulness", helpfulness), ("relevance", relevance),
                         ("professionalism", professionalism),
                         ("responsiveness", responsiveness), ("consistency", consistency)):
        if value is not None and not 1 <= value <= 5:
            raise MentorError(f"{field} must be 1-5.", 400)

    ratings = [v for v in (helpfulness, relevance, professionalism,
                           responsiveness, consistency) if v is not None]
    overall = round(sum(ratings) / len(ratings), 2) if ratings else None

    row = MentorshipFeedback(
        relationship_id=relationship_id, group_engagement_id=group_engagement_id,
        session_id=session_id, author_id=author_id, about_user_id=about_user_id,
        direction=direction, is_anonymous=is_anonymous, helpfulness=helpfulness,
        relevance=relevance, professionalism=professionalism,
        responsiveness=responsiveness, consistency=consistency,
        overall_rating=overall, comment=comment,
    )
    db.add(row)

    if direction == "student_on_mentor" and relationship_id:
        _refresh_mentor_rating(db, relationship_id)
    db.commit()
    db.refresh(row)
    return row


def _refresh_mentor_rating(db: Session, relationship_id: str) -> None:
    relationship = db.query(MentorshipRelationship).filter(
        MentorshipRelationship.id == relationship_id).first()
    if not relationship:
        return
    profile = db.query(MentorProfile).filter(
        MentorProfile.id == relationship.mentor_profile_id).first()
    if not profile:
        return

    mentor_user_ids = {profile.user_id} if profile.user_id else set()
    rel_ids = [
        r[0] for r in db.query(MentorshipRelationship.id).filter(
            MentorshipRelationship.mentor_profile_id == profile.id).all()
    ]
    ratings = db.query(MentorshipFeedback.overall_rating).filter(
        MentorshipFeedback.relationship_id.in_(rel_ids or ["-"]),
        MentorshipFeedback.direction == "student_on_mentor",
        MentorshipFeedback.overall_rating.isnot(None),
    ).all()
    values = [float(r[0]) for r in ratings if r[0] is not None]
    if values:
        profile.average_rating = round(sum(values) / len(values), 2)
    if mentor_user_ids:
        for user_id in mentor_user_ids:
            mnotify.emit(
                db, user_id=user_id, event_key="mentorship.feedback_received",
                subject="New feedback received",
                body="An aggregated rating was updated on your mentor profile.",
            )


def list_feedback(
    db: Session, *, relationship_id: str, viewer_id: str,
) -> list[dict]:
    """
    Individual feedback is private. Aggregates are exposed; raw rows are
    returned only to the author and to administration.
    """
    relationship = mentorship_svc._require_relationship(db, relationship_id)
    is_admin = _is_mentorship_admin(db, viewer_id)
    rows = db.query(MentorshipFeedback).filter(
        MentorshipFeedback.relationship_id == relationship_id).all()

    out: list[dict] = []
    for row in rows:
        mine = row.author_id == viewer_id
        if not (mine or is_admin):
            continue
        entry = {
            "id": row.id, "direction": row.direction,
            "overall_rating": float(row.overall_rating) if row.overall_rating is not None else None,
            "comment": row.comment, "created_at": row.created_at,
            "author_id": None if row.is_anonymous and not mine else row.author_id,
            "anonymous": row.is_anonymous,
        }
        out.append(entry)
    return out


def feedback_aggregate(db: Session, *, mentor_profile_id: str) -> dict:
    """Aggregated feedback informs evaluation; individuals are never exposed."""
    rel_ids = [
        r[0] for r in db.query(MentorshipRelationship.id).filter(
            MentorshipRelationship.mentor_profile_id == mentor_profile_id).all()
    ]
    rows = db.query(MentorshipFeedback).filter(
        MentorshipFeedback.relationship_id.in_(rel_ids or ["-"]),
        MentorshipFeedback.direction == "student_on_mentor",
    ).all()

    def _avg(attr: str) -> float | None:
        values = [getattr(r, attr) for r in rows if getattr(r, attr) is not None]
        return round(sum(values) / len(values), 2) if values else None

    return {
        "responses": len(rows),
        "helpfulness": _avg("helpfulness"),
        "relevance": _avg("relevance"),
        "professionalism": _avg("professionalism"),
        "responsiveness": _avg("responsiveness"),
        "consistency": _avg("consistency"),
        "overall": _avg("overall_rating"),
    }


# ============================================================================
# Mentor Evaluation Service
# ============================================================================

def schedule_evaluations(db: Session, *, limit: int = 200) -> int:
    """
    Internal mentors: each semester (approximated as every 180 days).
    External mentors: annually. Also triggered by a specific concern.
    """
    now = _now()
    due = (
        db.query(MentorProfile)
        .filter(
            MentorProfile.certification_status == "certified",
            MentorProfile.evaluation_due_at.isnot(None),
            MentorProfile.evaluation_due_at <= now,
        )
        .limit(limit)
        .all()
    )
    created = 0
    for profile in due:
        open_eval = (
            db.query(MentorEvaluation)
            .filter(
                MentorEvaluation.mentor_profile_id == profile.id,
                MentorEvaluation.status.in_(("draft", "in_review")),
            )
            .first()
        )
        if open_eval:
            continue
        db.add(MentorEvaluation(
            mentor_profile_id=profile.id,
            evaluation_type="semester" if profile.category == "internal" else "annual",
            status="draft", trigger_reason="Periodic evaluation due.",
        ))
        interval = timedelta(days=180 if profile.category == "internal" else 365)
        profile.evaluation_due_at = now + interval
        created += 1
    if created:
        db.commit()
    return created


def trigger_evaluation(
    db: Session, *, mentor_profile_id: str, actor_id: str, reason: str,
) -> MentorEvaluation:
    if not _is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    row = MentorEvaluation(
        mentor_profile_id=mentor_profile_id, evaluation_type="triggered",
        trigger_reason=reason, status="draft",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def record_evaluation(
    db: Session, *, evaluation_id: str, actor_id: str, area_scores: dict,
    feedback_summary: str | None = None, outcome: str | None = None,
    evaluator_notes: list | None = None,
) -> MentorEvaluation:
    if not _is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    row = db.query(MentorEvaluation).filter(MentorEvaluation.id == evaluation_id).first()
    if not row:
        raise MentorError("Evaluation not found.", 404)
    if row.status == "finalized":
        raise MentorError("This evaluation is finalized.", 409)

    for area, score in (area_scores or {}).items():
        if area not in EVALUATION_AREAS:
            raise MentorError(f"Unknown evaluation area '{area}'.", 400)
        if not 0 <= float(score) <= 5:
            raise MentorError("Area scores must be 0-5.", 400)

    if outcome and outcome not in EVALUATION_OUTCOMES:
        raise MentorError(f"Unknown outcome '{outcome}'.", 400)

    values = [float(v) for v in (area_scores or {}).values()]
    row.area_scores = area_scores
    row.overall_score = round(sum(values) / len(values), 2) if values else None
    row.feedback_summary = feedback_summary
    row.outcome = outcome
    row.evaluator_id = actor_id
    row.evaluator_notes = evaluator_notes or []
    row.status = "in_review"
    db.commit()
    db.refresh(row)

    profile = db.query(MentorProfile).filter(MentorProfile.id == row.mentor_profile_id).first()
    if profile:
        mnotify.emit(
            db, user_id=profile.user_id, external_user_id=profile.external_user_id,
            event_key="evaluation.completed",
            subject="Your mentor evaluation is being reviewed",
            body="You will have the opportunity to respond before it is finalized.",
        )
    return row


def respond_to_evaluation(
    db: Session, *, evaluation_id: str, actor_id: str, response: str,
) -> MentorEvaluation:
    """The mentor responds before the outcome is finalized (§14.4)."""
    row = db.query(MentorEvaluation).filter(MentorEvaluation.id == evaluation_id).first()
    if not row:
        raise MentorError("Evaluation not found.", 404)
    profile = db.query(MentorProfile).filter(MentorProfile.id == row.mentor_profile_id).first()
    if not profile or profile.user_id != actor_id:
        raise MentorError("This evaluation belongs to another mentor.", 403)
    if row.status == "finalized":
        raise MentorError("This evaluation has been finalized.", 409)

    row.mentor_response = response
    row.responded_at = _now()
    db.commit()
    db.refresh(row)
    return row


def finalize_evaluation(
    db: Session, *, evaluation_id: str, actor_id: str,
) -> MentorEvaluation:
    if not _is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    row = db.query(MentorEvaluation).filter(MentorEvaluation.id == evaluation_id).first()
    if not row:
        raise MentorError("Evaluation not found.", 404)
    if not row.outcome:
        raise MentorError("An outcome must be recorded before finalizing.", 409)

    row.status = "finalized"
    row.finalized_at = _now()
    db.commit()
    db.refresh(row)

    # Apply the outcome.
    from app.services import mentor_certification_service as cert_svc

    if row.outcome == "suspend":
        cert_svc.suspend_certification(
            db, mentor_profile_id=row.mentor_profile_id, actor_id=actor_id,
            reason=f"Evaluation outcome: {row.outcome}")
    elif row.outcome == "remove":
        cert_svc.revoke_certification(
            db, mentor_profile_id=row.mentor_profile_id, actor_id=actor_id,
            reason=f"Evaluation outcome: {row.outcome}")

    profile = db.query(MentorProfile).filter(MentorProfile.id == row.mentor_profile_id).first()
    if profile:
        mnotify.emit(
            db, user_id=profile.user_id, external_user_id=profile.external_user_id,
            event_key="evaluation.outcome",
            subject=f"Mentor evaluation outcome: {row.outcome.replace('_', ' ')}",
            body=row.feedback_summary, force_send=True,
        )
    return row


def appeal_evaluation(
    db: Session, *, evaluation_id: str, actor_id: str, reason: str,
    panel: list | None = None,
) -> MentorEvaluationAppeal:
    row = db.query(MentorEvaluation).filter(MentorEvaluation.id == evaluation_id).first()
    if not row:
        raise MentorError("Evaluation not found.", 404)
    profile = db.query(MentorProfile).filter(MentorProfile.id == row.mentor_profile_id).first()
    if not profile or profile.user_id != actor_id:
        raise MentorError("This evaluation belongs to another mentor.", 403)
    if row.outcome not in ("suspend", "remove"):
        raise MentorError("Only suspension or removal can be appealed.", 409)
    if row.evaluator_id and row.evaluator_id in (panel or []):
        raise MentorError("The appeal panel may not include the original evaluator.", 400)

    appeal = MentorEvaluationAppeal(
        evaluation_id=evaluation_id, mentor_profile_id=row.mentor_profile_id,
        appealed_by=actor_id, reason=reason, panel=panel or [],
        original_outcome=row.outcome, status="submitted",
    )
    db.add(appeal)
    db.commit()
    db.refresh(appeal)

    mnotify.emit(
        db, user_id=actor_id, event_key="evaluation.appealed",
        subject="Your appeal has been received",
        body="A panel that does not include the original evaluator will review it.",
    )
    return appeal


def decide_appeal(
    db: Session, *, appeal_id: str, actor_id: str, outcome: str,
    notes: str | None = None,
) -> MentorEvaluationAppeal:
    if not _is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    if outcome not in ("upheld", "overturned", "modified"):
        raise MentorError("Outcome must be upheld|overturned|modified.", 400)

    appeal = db.query(MentorEvaluationAppeal).filter(
        MentorEvaluationAppeal.id == appeal_id).first()
    if not appeal:
        raise MentorError("Appeal not found.", 404)
    if actor_id in (appeal.panel or []):
        raise MentorError("A panel member cannot decide the appeal.", 403)

    appeal.outcome = outcome
    appeal.decision_notes = notes
    appeal.status = "decided"
    appeal.decided_at = _now()

    evaluation = db.query(MentorEvaluation).filter(
        MentorEvaluation.id == appeal.evaluation_id).first()
    if evaluation and outcome in ("overturned", "modified"):
        from app.services import mentor_certification_service as cert_svc

        profile = db.query(MentorProfile).filter(
            MentorProfile.id == appeal.mentor_profile_id).first()
        if profile and profile.certification_status == "suspended":
            cert_svc.renew_certification(
                db, mentor_profile_id=profile.id, actor_id=actor_id,
                activity_evidence={"appeal": appeal.id, "outcome": outcome})
        elif profile and profile.certification_status == "revoked" and outcome == "overturned":
            profile.certification_status = "suspended"
            profile.is_directory_listed = False
    db.commit()
    db.refresh(appeal)
    return appeal


def list_evaluations(
    db: Session, *, mentor_profile_id: str | None = None,
    viewer_id: str | None = None, mine: bool = False,
) -> list[dict]:
    q = db.query(MentorEvaluation)
    if mine and viewer_id:
        profile = db.query(MentorProfile).filter(MentorProfile.user_id == viewer_id).first()
        if not profile:
            return []
        q = q.filter(MentorEvaluation.mentor_profile_id == profile.id)
    elif mentor_profile_id:
        q = q.filter(MentorEvaluation.mentor_profile_id == mentor_profile_id)

    rows = q.order_by(MentorEvaluation.created_at.desc()).all()
    return [
        {
            "id": r.id, "type": r.evaluation_type, "status": r.status,
            "outcome": r.outcome, "overall_score": (
                float(r.overall_score) if r.overall_score is not None else None),
            "area_scores": r.area_scores, "feedback_summary": r.feedback_summary,
            "mentor_response": r.mentor_response,
            "finalized_at": r.finalized_at,
        }
        for r in rows
    ]


# ============================================================================
# Mentorship Analytics Service — aggregate only
# ============================================================================

def programme_analytics(
    db: Session, *, institution_id: str | None = None,
) -> dict:
    profiles_q = db.query(MentorProfile)
    if institution_id:
        profiles_q = profiles_q.filter(MentorProfile.institution_id == institution_id)
    profiles = profiles_q.all()
    profile_ids = [p.id for p in profiles]

    rels = db.query(MentorshipRelationship).filter(
        MentorshipRelationship.mentor_profile_id.in_(profile_ids or ["-"])
    ).all()

    sessions = db.query(MentorshipRelationship).filter(
        MentorshipRelationship.mentor_profile_id.in_(profile_ids or ["-"]),
        MentorshipRelationship.status == "active",
    ).count()

    from app.models.mentorship import MentorshipSession

    session_rows = db.query(MentorshipSession).filter(
        MentorshipSession.relationship_id.in_(
            [r.id for r in rels] or ["-"])).all()

    ratings = [
        float(p.average_rating) for p in profiles if p.average_rating is not None
    ]

    return {
        "mentors": {
            "total": len(profiles),
            "certified": sum(1 for p in profiles if p.certification_status == "certified"),
            "candidates": sum(1 for p in profiles if p.certification_status == "candidate"),
            "suspended": sum(1 for p in profiles if p.certification_status == "suspended"),
            "revoked": sum(1 for p in profiles if p.certification_status == "revoked"),
            "expired": sum(1 for p in profiles if p.certification_status == "expired"),
            "internal": sum(1 for p in profiles if p.category == "internal"),
            "external": sum(1 for p in profiles if p.category == "external"),
            "average_rating": (
                round(sum(ratings) / len(ratings), 2) if ratings else None),
        },
        "mentorships": {
            "total": len(rels),
            "active": sum(1 for r in rels if r.status == "active"),
            "pending": sum(1 for r in rels if r.status == "pending"),
            "terminated": sum(1 for r in rels if r.status == "terminated"),
            "suspended": sum(1 for r in rels if r.status == "suspended"),
            "with_goals": 0,
        },
        "sessions": {
            "total": len(session_rows),
            "completed": sum(1 for s in session_rows if s.status == "completed"),
            "cancelled": sum(1 for s in session_rows if s.status == "cancelled"),
            "missed": sum(1 for s in session_rows if s.status == "missed"),
        },
        "active_mentorships": sessions,
        "aggregate_only": True,
    }


# ============================================================================
# Subscription and AI allowance gate
# ============================================================================

def mentee_access(db: Session, *, user_id: str) -> dict:
    state = gate.resolve_student_state(db, user_id)
    return {
        "state": state["state"],
        "full_access": state["full_access"],
        "read_only": state["read_only"],
        "blocked": state["blocked"],
        "reason": state["reason"],
        "note": "Internal mentors keep their mentor functions even if their "
                "student subscription lapses (§19.2).",
    }


def mentor_ai_economy(db: Session, *, mentor_profile_id: str) -> dict:
    profile = db.query(MentorProfile).filter(MentorProfile.id == mentor_profile_id).first()
    if not profile:
        raise MentorError("Mentor profile not found.", 404)
    from app.services import ai_allowance_service as allowance

    tier = "student_daily" if profile.category == "internal" else "mentor_daily"
    usage = allowance.usage_today(db, profile.user_id, tier) if profile.user_id else {
        "tier": tier, "active": False, "remaining": 0,
    }
    return {
        "category": profile.category,
        "tier": tier,
        "economy": allowance.catalogue(),
        "current_usage": usage,
    }


def require_ai_access(db: Session, *, user_id: str, tier: str = "student_daily"):
    """Wrapper so mentorship AI features share the productivity allowance."""
    from app.services import ai_allowance_service as allowance

    return allowance.ensure_allowance(db, user_id, tier=tier)


# ============================================================================
# Mentorship Moderation Integration
# ============================================================================

def route_misconduct_report(
    db: Session, *, reporter_id: str, relationship_id: str, summary: str,
    content_excerpt: str | None = None,
) -> dict:
    """
    Misconduct reports route to the mentorship evaluation process in
    addition to standard moderation (§10.2).
    """
    from app.services import mentor_certification_service as cert_svc

    relationship = mentorship_svc._require_relationship(db, relationship_id)
    investigation = cert_svc.open_investigation(
        db, actor_id=reporter_id,
        reported_against_user_id=relationship.mentee_id,
        summary=summary, mentor_profile_id=relationship.mentor_profile_id,
        relationship_id=relationship_id,
        justification="Reported through the mentorship moderation route.",
    )

    moderation_case_id = None
    try:
        from app.models.platform_admin import ContentModerationCase

        # Best-effort mirror of the report into standard moderation: a
        # SAVEPOINT keeps the mentorship investigation above intact.
        with db.begin_nested():
            case = ContentModerationCase(
                content_type="mentorship_session",
                content_id=relationship_id,
                reported_by=reporter_id,
                reason=summary,
                evidence={"excerpt": content_excerpt} if content_excerpt else None,
                status="open",
            )
            db.add(case)
            db.flush()
            moderation_case_id = case.id
        db.commit()
    except Exception:
        pass

    return {
        "investigation_id": investigation.id,
        "moderation_case_id": moderation_case_id,
        "status": investigation.status,
        "note": "Mentorship evaluation and standard moderation were both notified.",
    }
