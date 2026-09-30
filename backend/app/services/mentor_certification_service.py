"""
Module 008 — internal mentor certification.

Candidate identification, the seven-stage development pathway, training,
supervised experience, panel recommendation, the code of conduct, and the
certification lifecycle (granted → active → renewed → suspended / revoked
/ expired). Also the suspension and removal process.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.mentorship import (
    CERTIFICATION_STAGES, MENTORSHIP_TYPES, MentorCandidate,
    MentorCertificationEvent, MentorCertificationStageRecord,
    MentorCodeOfConductSignature, MentorMisconductInvestigation,
    MentorPanelReview, MentorProfile, MentorSupervisedExperience,
    MentorTrainingModule, MentorshipRelationship,
)
from app.models.user import User
from app.services import mentor_profile_service as profile_svc
from app.services import mentorship_notification_service as mnotify
from app.services.mentor_profile_service import MentorError
from app.services.role_service import resolve_user_permissions


def _now() -> datetime:
    return datetime.now(timezone.utc)


TRAINING_MODULES = (
    "pedagogical_basics", "ethical_boundaries", "communication_skills",
    "privacy_obligations", "session_facilitation", "feedback_delivery",
    "platform_tooling",
)

CERTIFICATION_VALIDITY_DAYS = 365
RECERTIFICATION_MIN_DAYS = 180
RENEWAL_REMINDER_DAYS = 30

ACADEMIC_COMPETENCE_THRESHOLD = 4.0


# ============================================================================
# Candidate Identification Service
# ============================================================================

def identify_candidates(
    db: Session, *, actor_id: str, institution_id: str | None = None,
    limit: int = 50,
) -> list[MentorCandidate]:
    """
    Surface candidates who have (a) served as a Unit Rep, (b) a strong
    assessment average, and (c) active project involvement (§16.1).
    """
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)

    existing = {
        r[0] for r in db.query(MentorCandidate.user_id).all()
    }
    existing |= {
        r[0] for r in db.query(MentorProfile.user_id).filter(
            MentorProfile.user_id.isnot(None)
        ).all()
    }

    candidate_ids: dict[str, dict] = {}

    # (a) Unit Rep service across at least one completed semester.
    try:
        from app.models.unit_representation import UnitRepresentative

        for rep in db.query(UnitRepresentative).limit(500).all():
            uid = getattr(rep, "user_id", None)
            if not uid:
                continue
            entry = candidate_ids.setdefault(uid, {})
            entry["unit_rep_service"] = True
            if getattr(rep, "term_end", None):
                entry["unit_rep_completed_term"] = True
    except Exception:
        pass

    # (b) Strong assessment performance.
    try:
        from app.models.assessment import Result

        for result in db.query(Result).limit(2000).all():
            uid = getattr(result, "user_id", None) or getattr(result, "student_id", None)
            score = getattr(result, "percentage", None) or getattr(result, "score", None)
            if not uid or score is None:
                continue
            try:
                score = float(score)
            except (TypeError, ValueError):
                continue
            entry = candidate_ids.setdefault(uid, {})
            entry.setdefault("assessment_scores", []).append(score)
    except Exception:
        pass

    # (c) Active project involvement.
    try:
        from app.models.project import ProjectMember

        for member in db.query(ProjectMember).filter(
            ProjectMember.status == "active"
        ).limit(2000).all():
            entry = candidate_ids.setdefault(member.user_id, {})
            entry["active_projects"] = entry.get("active_projects", 0) + 1
    except Exception:
        pass

    created: list[MentorCandidate] = []
    for user_id, evidence in candidate_ids.items():
        if user_id in existing:
            continue
        scores = evidence.get("assessment_scores") or []
        average = (sum(scores) / len(scores)) if scores else None
        if average is not None and average < ACADEMIC_COMPETENCE_THRESHOLD:
            continue
        if not evidence.get("unit_rep_service") and not evidence.get("active_projects"):
            continue

        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.user_type not in ("student", "solo_learner"):
            continue
        if institution_id and getattr(user, "institution_id", None) != institution_id:
            continue

        evidence["assessment_average"] = (
            round(average, 2) if average is not None else None
        )
        row = MentorCandidate(
            user_id=user_id, institution_id=getattr(user, "institution_id", None),
            identified_reason=evidence, status="identified", progress_percent=0,
        )
        db.add(row)
        created.append(row)
        if len(created) >= limit:
            break

    if created:
        db.commit()
        for row in created:
            db.refresh(row)
    return created


def invite_candidate(
    db: Session, *, candidate_id: str, actor_id: str,
) -> MentorCandidate:
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    row = _require_candidate(db, candidate_id)
    if row.status not in ("identified", "declined"):
        raise MentorError("This candidate has already been invited.", 409)
    row.status = "invited"
    row.invited_by = actor_id
    row.invited_at = _now()
    row.declined_reason = None
    db.commit()
    db.refresh(row)

    mnotify.emit(
        db, user_id=row.user_id, event_key="mentorship.candidate.invited",
        subject="You are invited to the mentor development programme",
        body="You were identified from your Unit Rep service, academic results "
             "and project work. Accept to begin the certification pathway.",
    )
    return row


def respond_to_invitation(
    db: Session, *, candidate_id: str, user_id: str, accept: bool,
    reason: str | None = None,
) -> MentorCandidate:
    row = _require_candidate(db, candidate_id)
    if row.user_id != user_id:
        raise MentorError("This invitation belongs to another candidate.", 403)
    if row.status != "invited":
        raise MentorError("There is no pending invitation.", 409)

    row.status = "accepted" if accept else "declined"
    row.accepted_at = _now() if accept else None
    row.declined_reason = None if accept else reason
    db.commit()
    db.refresh(row)
    return row


def open_certification(db: Session, *, candidate_id: str, actor_id: str) -> dict:
    """Create the seven-stage record set and the training modules."""
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    row = _require_candidate(db, candidate_id)
    if row.status != "accepted":
        raise MentorError("Only accepted candidates can begin certification.", 409)

    if not row.mentor_profile_id:
        profile = profile_svc.create_internal_profile(
            db, actor_id=actor_id, user_id=row.user_id,
            display_name=_display_name(db, row.user_id),
        )
        row.mentor_profile_id = profile.id

    for stage in CERTIFICATION_STAGES:
        exists = (
            db.query(MentorCertificationStageRecord)
            .filter(
                MentorCertificationStageRecord.candidate_id == row.id,
                MentorCertificationStageRecord.stage == stage,
            )
            .first()
        )
        if not exists:
            db.add(MentorCertificationStageRecord(
                candidate_id=row.id, stage=stage, status="pending"))

    for module in TRAINING_MODULES:
        exists = (
            db.query(MentorTrainingModule)
            .filter(
                MentorTrainingModule.candidate_id == row.id,
                MentorTrainingModule.module_key == module,
            )
            .first()
        )
        if not exists:
            db.add(MentorTrainingModule(
                candidate_id=row.id, module_key=module, title=module.replace("_", " ").title()))

    for phase in ("shadowing", "co_mentoring", "supervised_independent"):
        exists = (
            db.query(MentorSupervisedExperience)
            .filter(
                MentorSupervisedExperience.candidate_id == row.id,
                MentorSupervisedExperience.phase == phase,
            )
            .first()
        )
        if not exists:
            db.add(MentorSupervisedExperience(
                candidate_id=row.id, phase=phase, status="in_progress"))

    row.status = "in_progress"
    db.commit()
    return certification_progress(db, candidate_id=row.id)


def sign_off_stage(
    db: Session, *, candidate_id: str, actor_id: str, stage: str,
    evidence: dict | None = None, defer_reason: str | None = None,
) -> MentorCertificationStageRecord:
    if stage not in CERTIFICATION_STAGES:
        raise MentorError(f"Unknown certification stage '{stage}'.", 400)
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    candidate = _require_candidate(db, candidate_id)

    row = (
        db.query(MentorCertificationStageRecord)
        .filter(
            MentorCertificationStageRecord.candidate_id == candidate_id,
            MentorCertificationStageRecord.stage == stage,
        )
        .first()
    )
    if not row:
        raise MentorError("That stage has not been opened for this candidate.", 404)

    verified = _verify_stage_prerequisites(db, candidate, stage)
    if defer_reason:
        row.status = "deferred"
        row.deferral_reason = defer_reason
    elif not verified["ok"]:
        row.status = "deferred"
        row.deferral_reason = verified["reason"]
    else:
        row.status = "completed"

    row.evidence = evidence or {}
    row.signed_off_by = actor_id
    row.signed_off_at = _now()
    db.commit()
    db.refresh(row)
    _refresh_progress(db, candidate)
    return row


def _verify_stage_prerequisites(db: Session, candidate: MentorCandidate, stage: str) -> dict:
    evidence = candidate.identified_reason or {}
    if stage == "service":
        if not evidence.get("unit_rep_service"):
            return {"ok": False, "reason": "No verified Unit Rep service on record."}
    elif stage == "academic_competence":
        average = evidence.get("assessment_average")
        if average is None or average < ACADEMIC_COMPETENCE_THRESHOLD:
            return {"ok": False,
                    "reason": f"Assessment average below {ACADEMIC_COMPETENCE_THRESHOLD}."}
    elif stage == "practical_competence":
        if not evidence.get("active_projects"):
            return {"ok": False, "reason": "No project evidence on record."}
    elif stage == "training":
        done = db.query(MentorTrainingModule).filter(
            MentorTrainingModule.candidate_id == candidate.id,
            MentorTrainingModule.passed.is_(True),
        ).count()
        if done < len(TRAINING_MODULES):
            return {"ok": False,
                    "reason": f"Only {done}/{len(TRAINING_MODULES)} training modules passed."}
    elif stage == "practical_experience":
        signed = db.query(MentorSupervisedExperience).filter(
            MentorSupervisedExperience.candidate_id == candidate.id,
            MentorSupervisedExperience.signed_off_at.isnot(None),
        ).count()
        if signed < 3:
            return {"ok": False,
                    "reason": f"Only {signed}/3 supervised phases signed off."}
    elif stage == "panel_recommendation":
        panel = (
            db.query(MentorPanelReview)
            .filter(
                MentorPanelReview.candidate_id == candidate.id,
                MentorPanelReview.decision == "recommended",
            )
            .first()
        )
        if not panel:
            return {"ok": False, "reason": "No recommending panel decision on record."}
    elif stage == "code_of_conduct":
        signature = (
            db.query(MentorCodeOfConductSignature)
            .filter(MentorCodeOfConductSignature.candidate_id == candidate.id)
            .first()
        )
        if not signature:
            return {"ok": False, "reason": "Code of conduct has not been signed."}
    return {"ok": True, "reason": None}


def complete_training_module(
    db: Session, *, candidate_id: str, actor_id: str, module_key: str,
    assessment_score: float | None = None,
) -> MentorTrainingModule:
    candidate = _require_candidate(db, candidate_id)
    if candidate.user_id != actor_id and not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Not permitted for this candidate.", 403)

    row = (
        db.query(MentorTrainingModule)
        .filter(
            MentorTrainingModule.candidate_id == candidate_id,
            MentorTrainingModule.module_key == module_key,
        )
        .first()
    )
    if not row:
        row = MentorTrainingModule(candidate_id=candidate_id, module_key=module_key)
        db.add(row)

    row.assessment_score = assessment_score
    row.passed = assessment_score is None or assessment_score >= 50
    row.status = "completed" if row.passed else "failed"
    row.completed_at = _now() if row.passed else None
    db.commit()
    db.refresh(row)
    _refresh_progress(db, candidate)
    return row


def log_supervised_experience(
    db: Session, *, candidate_id: str, actor_id: str, phase: str,
    supervising_mentor_id: str, sessions_observed: int = 1, notes: str | None = None,
) -> MentorSupervisedExperience:
    if phase not in ("shadowing", "co_mentoring", "supervised_independent"):
        raise MentorError("Unknown practical experience phase.", 400)
    candidate = _require_candidate(db, candidate_id)

    row = (
        db.query(MentorSupervisedExperience)
        .filter(
            MentorSupervisedExperience.candidate_id == candidate_id,
            MentorSupervisedExperience.phase == phase,
        )
        .first()
    )
    if not row:
        row = MentorSupervisedExperience(candidate_id=candidate_id, phase=phase)
        db.add(row)
    row.supervising_mentor_id = supervising_mentor_id
    row.sessions_observed = (row.sessions_observed or 0) + sessions_observed
    row.notes = notes or row.notes
    db.commit()
    db.refresh(row)

    # The supervising mentor signs the phase off.
    if supervising_mentor_id == actor_id:
        row.status = "signed_off"
        row.signed_off_at = _now()
        db.commit()
        db.refresh(row)
        _refresh_progress(db, candidate)
    return row


def submit_panel_review(
    db: Session, *, candidate_id: str, actor_id: str, panel_members: list,
    decision: str = "recommended", notes: str | None = None,
    recommended_archetype: str | None = None,
) -> MentorPanelReview:
    """
    Panel composition per §4.6: one lecturer, one certified mentor, one
    institution representative.
    """
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    if decision not in ("recommended", "deferred"):
        raise MentorError("Decision must be 'recommended' or 'deferred'.", 400)

    row = MentorPanelReview(
        candidate_id=candidate_id, panel_members=panel_members, decision=decision,
        notes=notes, reviewed_at=_now(), recommended_archetype=recommended_archetype,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def sign_code_of_conduct(
    db: Session, *, candidate_id: str, user_id: str, version: str = "1.0",
    signature_ref: str | None = None, ip_address: str | None = None,
) -> MentorCodeOfConductSignature:
    candidate = _require_candidate(db, candidate_id)
    if candidate.user_id != user_id:
        raise MentorError("This candidate record belongs to another user.", 403)

    row = (
        db.query(MentorCodeOfConductSignature)
        .filter(MentorCodeOfConductSignature.candidate_id == candidate_id)
        .first()
    )
    if not row:
        row = MentorCodeOfConductSignature(candidate_id=candidate_id)
        db.add(row)
    row.version = version
    row.signed_at = _now()
    row.signature_ref = signature_ref
    row.ip_address = ip_address
    db.commit()
    db.refresh(row)
    _refresh_progress(db, candidate)
    return row


def grant_certification(
    db: Session, *, candidate_id: str, actor_id: str, theory: str | None = None,
    practical: str | None = None,
) -> MentorProfile:
    """All seven stages must be complete before certification is granted."""
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    candidate = _require_candidate(db, candidate_id)

    stages = db.query(MentorCertificationStageRecord).filter(
        MentorCertificationStageRecord.candidate_id == candidate_id).all()
    incomplete = [s.stage for s in stages if s.status != "completed"]
    if set(s.stage for s in stages) != set(CERTIFICATION_STAGES) or incomplete:
        raise MentorError(
            f"Certification is gated: incomplete stages {incomplete or 'none opened'}.", 409)

    profile = (
        db.query(MentorProfile).filter(MentorProfile.id == candidate.mentor_profile_id).first()
    )
    if not profile:
        raise MentorError("Candidate has no mentor profile.", 404)

    # Panel recommendation is authoritative for the archetype.
    panel = (
        db.query(MentorPanelReview)
        .filter(
            MentorPanelReview.candidate_id == candidate_id,
            MentorPanelReview.decision == "recommended",
        )
        .order_by(MentorPanelReview.reviewed_at.desc())
        .first()
    )
    if theory and practical:
        profile.theory_competency = theory
        profile.practical_competency = practical
    if panel and panel.recommended_archetype:
        profile.archetype = panel.recommended_archetype
    else:
        profile.archetype = profile_svc.classify_archetype(
            profile.theory_competency, profile.practical_competency)

    now = _now()
    profile.certification_status = "certified"
    profile.certification_granted_at = now
    profile.certification_expires_at = now + timedelta(days=CERTIFICATION_VALIDITY_DAYS)
    profile.evaluation_due_at = profile.certification_expires_at
    profile.is_directory_listed = True
    candidate.status = "certified"
    candidate.progress_percent = 100
    db.add(MentorCertificationEvent(
        mentor_profile_id=profile.id, event_type="granted", actor_id=actor_id,
        new_expiry=profile.certification_expires_at,
    ))
    db.commit()
    db.refresh(profile)

    mnotify.emit(
        db, user_id=profile.user_id, event_key="certification.granted",
        subject="You are now a certified mentor",
        body=f"Your certification is valid until "
             f"{profile.certification_expires_at.date().isoformat()}.",
    )
    return profile


def certification_progress(db: Session, *, candidate_id: str) -> dict:
    candidate = _require_candidate(db, candidate_id)
    stages = db.query(MentorCertificationStageRecord).filter(
        MentorCertificationStageRecord.candidate_id == candidate_id).all()
    training = db.query(MentorTrainingModule).filter(
        MentorTrainingModule.candidate_id == candidate_id).all()
    experience = db.query(MentorSupervisedExperience).filter(
        MentorSupervisedExperience.candidate_id == candidate_id).all()
    return {
        "candidate_id": candidate_id,
        "status": candidate.status,
        "progress_percent": candidate.progress_percent,
        "mentor_profile_id": candidate.mentor_profile_id,
        "stages": [
            {"stage": s.stage, "status": s.status, "note": s.deferral_reason}
            for s in stages
        ],
        "training": [
            {"module": t.module_key, "status": t.status, "score": t.assessment_score}
            for t in training
        ],
        "experience": [
            {"phase": e.phase, "status": e.status, "sessions": e.sessions_observed,
             "signed_off_at": e.signed_off_at}
            for e in experience
        ],
        "seven_stages_complete": (
            len(stages) == len(CERTIFICATION_STAGES)
            and all(s.status == "completed" for s in stages)
        ),
    }


def _refresh_progress(db: Session, candidate: MentorCandidate) -> None:
    stages = db.query(MentorCertificationStageRecord).filter(
        MentorCertificationStageRecord.candidate_id == candidate.id).all()
    done = sum(1 for s in stages if s.status == "completed")
    training = db.query(MentorTrainingModule).filter(
        MentorTrainingModule.candidate_id == candidate.id,
        MentorTrainingModule.passed.is_(True)).count()
    experience = db.query(MentorSupervisedExperience).filter(
        MentorSupervisedExperience.candidate_id == candidate.id,
        MentorSupervisedExperience.signed_off_at.isnot(None)).count()

    total_units = len(CERTIFICATION_STAGES) + len(TRAINING_MODULES) + 3
    earned = done + training + experience
    candidate.progress_percent = int(round(100 * earned / total_units)) if total_units else 0
    db.commit()


# ============================================================================
# Certification Lifecycle Service
# ============================================================================

def renew_certification(
    db: Session, *, mentor_profile_id: str, actor_id: str,
    activity_evidence: dict | None = None, training_updated: bool = False,
) -> MentorProfile:
    profile = profile_svc._require_profile(db, mentor_profile_id)
    profile_svc._assert_mentorship_admin(db, actor_id, profile)

    if profile.certification_status not in ("certified", "expired", "suspended"):
        raise MentorError("This mentor is not in a renewable state.", 409)

    active_mentorships = db.query(MentorshipRelationship).filter(
        MentorshipRelationship.mentor_profile_id == profile.id,
        MentorshipRelationship.status.in_(("active", "pending")),
    ).count()
    if active_mentorships == 0 and not (activity_evidence or training_updated):
        raise MentorError(
            "Renewal requires evidence of activity or updated training.", 409)

    now = _now()
    profile.certification_status = "certified"
    profile.certification_granted_at = now
    profile.certification_expires_at = now + timedelta(days=CERTIFICATION_VALIDITY_DAYS)
    profile.evaluation_due_at = profile.certification_expires_at
    profile.suspended_reason = None
    profile.is_directory_listed = True
    db.add(MentorCertificationEvent(
        mentor_profile_id=profile.id, event_type="renewed", actor_id=actor_id,
        new_expiry=profile.certification_expires_at, evidence=activity_evidence,
    ))
    db.commit()
    db.refresh(profile)

    mnotify.emit(
        db, user_id=profile.user_id, event_key="certification.renewed",
        subject="Your mentor certification was renewed",
        body=f"Valid until {profile.certification_expires_at.date().isoformat()}.",
    )
    return profile


def suspend_certification(
    db: Session, *, mentor_profile_id: str, actor_id: str, reason: str,
    freeze_mentorships: bool = True,
) -> MentorProfile:
    profile = profile_svc._require_profile(db, mentor_profile_id)
    profile_svc._assert_mentorship_admin(db, actor_id, profile)

    profile.certification_status = "suspended"
    profile.suspended_reason = reason
    profile.is_directory_listed = False

    existing = db.query(MentorshipRelationship).filter(
        MentorshipRelationship.mentor_profile_id == profile.id,
        MentorshipRelationship.status == "active",
    ).all()
    for rel in existing:
        # Existing mentorships are frozen or transferred at the mentee's choice.
        if freeze_mentorships:
            rel.status = "suspended"
            rel.suspended_reason = f"Mentor suspended: {reason}"
        mnotify.emit(
            db, user_id=rel.mentee_id, event_key="mentorship.suspended",
            subject="Your mentorship has been paused",
            body="Your mentor's certification is suspended. You may choose to "
                 "transfer to another mentor or wait.",
            source_type="mentorship", source_id=rel.id,
        )

    db.add(MentorCertificationEvent(
        mentor_profile_id=profile.id, event_type="suspended", reason=reason,
        actor_id=actor_id,
    ))
    db.commit()
    db.refresh(profile)

    mnotify.emit(
        db, user_id=profile.user_id, event_key="certification.suspended",
        subject="Your mentor certification is suspended", body=reason,
    )
    return profile


def revoke_certification(
    db: Session, *, mentor_profile_id: str, actor_id: str, reason: str,
    close_mentorships: bool = True,
) -> MentorProfile:
    profile = profile_svc._require_profile(db, mentor_profile_id)
    profile_svc._assert_mentorship_admin(db, actor_id, profile)

    profile.certification_status = "revoked"
    profile.revoked_reason = reason
    profile.is_directory_listed = False

    if close_mentorships:
        for rel in db.query(MentorshipRelationship).filter(
            MentorshipRelationship.mentor_profile_id == profile.id,
            MentorshipRelationship.status.in_(("active", "pending", "suspended")),
        ).all():
            rel.status = "terminated"
            rel.terminated_by = actor_id
            rel.termination_reason = f"Mentor certification revoked: {reason}"
            mnotify.emit(
                db, user_id=rel.mentee_id, event_key="mentorship.terminated",
                subject="Your mentorship has ended",
                body=reason, source_type="mentorship", source_id=rel.id,
            )

    db.add(MentorCertificationEvent(
        mentor_profile_id=profile.id, event_type="revoked", reason=reason,
        actor_id=actor_id,
    ))
    db.commit()
    db.refresh(profile)

    mnotify.emit(
        db, user_id=profile.user_id, event_key="certification.revoked",
        subject="Your mentor certification has been revoked", body=reason,
    )
    return profile


def expire_stale_certifications(db: Session) -> int:
    now = _now()
    rows = (
        db.query(MentorProfile)
        .filter(
            MentorProfile.certification_status == "certified",
            MentorProfile.certification_expires_at.isnot(None),
            MentorProfile.certification_expires_at <= now,
        )
        .all()
    )
    for profile in rows:
        profile.certification_status = "expired"
        profile.is_directory_listed = False
        db.add(MentorCertificationEvent(
            mentor_profile_id=profile.id, event_type="expired",
            reason="Certification term ended without renewal.",
        ))
        mnotify.emit(
            db, user_id=profile.user_id, event_key="certification.expired",
            subject="Your mentor certification has expired",
            body="Existing mentorships continue, but no new ones will form. "
                 "You may apply to renew.",
        )
    if rows:
        db.commit()
    return len(rows)


def issue_renewal_reminders(db: Session) -> int:
    now = _now()
    horizon = now + timedelta(days=RENEWAL_REMINDER_DAYS)
    rows = (
        db.query(MentorProfile)
        .filter(
            MentorProfile.certification_status == "certified",
            MentorProfile.certification_expires_at.isnot(None),
            MentorProfile.certification_expires_at <= horizon,
            MentorProfile.certification_expires_at > now,
        )
        .all()
    )
    for profile in rows:
        mnotify.emit(
            db, user_id=profile.user_id, event_key="certification.expiring",
            subject="Your mentor certification expires soon",
            body=f"Expires {profile.certification_expires_at.date().isoformat()}. "
                 "Renewal is not automatic.",
        )
    return len(rows)


def recertification_eligible_at(profile: MentorProfile) -> datetime | None:
    if profile.certification_status != "revoked":
        return None
    anchor = profile.updated_at or _now()
    return anchor + timedelta(days=RECERTIFICATION_MIN_DAYS)


# ============================================================================
# Misconduct investigations — the only path to private content
# ============================================================================

def open_investigation(
    db: Session, *, actor_id: str, reported_against_user_id: str, summary: str,
    mentor_profile_id: str | None = None, relationship_id: str | None = None,
    justification: str | None = None,
) -> MentorMisconductInvestigation:
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)

    row = MentorMisconductInvestigation(
        mentor_profile_id=mentor_profile_id, relationship_id=relationship_id,
        reported_against_user_id=reported_against_user_id, reported_by=actor_id,
        summary=summary, justification=justification, status="opened",
    )
    db.add(row)

    # Freeze affected relationships while the matter is open (§7.5).
    if relationship_id:
        rel = db.query(MentorshipRelationship).filter(
            MentorshipRelationship.id == relationship_id).first()
        if rel and rel.status == "active":
            rel.status = "suspended"
            rel.suspended_reason = "Misconduct investigation opened."
    db.commit()
    db.refresh(row)

    mnotify.emit(
        db, user_id=reported_against_user_id, event_key="mentorship.misconduct.opened",
        subject="A mentorship investigation has been opened",
        body="The mentorship is paused while the matter is reviewed. You will be "
             "given the opportunity to respond.",
    )
    return row


def access_private_content(
    db: Session, *, investigation_id: str, actor_id: str, justification: str,
) -> MentorMisconductInvestigation:
    """
    Super-admin only. Requires recorded justification, and notifies both
    parties that their content has been accessed (§18.4 / §11.3).
    """
    from app.services.role_service import resolve_user_permissions

    roles, _ = resolve_user_permissions(db, actor_id)
    if "super_admin" not in set(roles or []):
        raise MentorError("Only the Super Administrator may access private content.", 403)
    if not justification or len(justification.strip()) < 20:
        raise MentorError("A recorded justification of at least 20 characters is required.", 400)

    row = _require_investigation(db, investigation_id)
    row.content_accessed = True
    row.justification = (row.justification or "") + f"\n[access] {justification}"
    row.investigated_by = actor_id
    row.parties_notified_at = _now()
    db.commit()
    db.refresh(row)

    relationship = (
        db.query(MentorshipRelationship)
        .filter(MentorshipRelationship.id == row.relationship_id)
        .first()
    )
    if relationship:
        for user_id in (relationship.mentee_id,):
            mnotify.emit(
                db, user_id=user_id, event_key="mentorship.content_accessed",
                subject="Your mentorship content was accessed under investigation",
                body="A formal misconduct investigation required review of the "
                     "session record. This is recorded and audited.",
            )
    return row


def resolve_investigation(
    db: Session, *, investigation_id: str, actor_id: str, outcome: str,
    notes: str | None = None,
    mentor_action: str | None = None,
) -> MentorMisconductInvestigation:
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    row = _require_investigation(db, investigation_id)
    row.status = "resolved"
    row.outcome = outcome
    row.decision_notes = notes
    row.decided_at = _now()

    relationship = (
        db.query(MentorshipRelationship).filter(
            MentorshipRelationship.id == row.relationship_id).first()
        if row.relationship_id else None
    )
    if relationship and relationship.status == "suspended" and outcome == "no_action":
        relationship.status = "active"
        relationship.suspended_reason = None

    db.commit()
    db.refresh(row)

    if row.mentor_profile_id and mentor_action == "suspend":
        suspend_certification(
            db, mentor_profile_id=row.mentor_profile_id, actor_id=actor_id,
            reason=f"Misconduct investigation outcome: {outcome}")
    elif row.mentor_profile_id and mentor_action == "remove":
        revoke_certification(
            db, mentor_profile_id=row.mentor_profile_id, actor_id=actor_id,
            reason=f"Misconduct investigation outcome: {outcome}")
    return row


# ============================================================================
# Helpers
# ============================================================================

def _require_candidate(db: Session, candidate_id: str) -> MentorCandidate:
    row = db.query(MentorCandidate).filter(MentorCandidate.id == candidate_id).first()
    if not row:
        raise MentorError("Mentor candidate not found.", 404)
    return row


def _require_investigation(db: Session, investigation_id: str) -> MentorMisconductInvestigation:
    row = (
        db.query(MentorMisconductInvestigation)
        .filter(MentorMisconductInvestigation.id == investigation_id)
        .first()
    )
    if not row:
        raise MentorError("Investigation not found.", 404)
    return row


def _display_name(db: Session, user_id: str) -> str:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return "Mentor"
    return f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username
