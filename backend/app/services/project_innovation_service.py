"""
Module 006 — the innovation ecosystem.

Group I (problem statements), J (innovation challenges), K (testing),
L (expert evaluation), M (awards) and N (incubation referral).
"""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.project import Project, ProjectMember
from app.models.project_innovation import (
    AWARD_STATUSES, CHALLENGE_STATUSES, PROBLEM_STATUSES,
    AwardVerificationRecord, ChallengeExpert, ChallengeExpertReview,
    ChallengeRegistration, ChallengeSubmission, ChallengeTeam,
    ChallengeTeamMember, IncubationReferral, InnovationChallenge,
    ProblemStatement, ProjectAward, ProjectTestPlan, ProjectTestRun,
)
from app.models.user import User
from app.services import project_notification_service as pnotify
from app.services import project_service as project_svc
from app.services.project_service import ProjectError


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Group I — Problem repository
# ============================================================================

def register_problem(
    db: Session, *, submitter_id: str, title: str, description: str | None = None,
    domain: str | None = None, origin_type: str = "student",
    beneficiary: str | None = None, impact_statement: str | None = None,
    institution_id: str | None = None,
) -> ProblemStatement:
    row = ProblemStatement(
        submitted_by=submitter_id, institution_id=institution_id, title=title,
        description=description, domain=domain, origin_type=origin_type,
        beneficiary=beneficiary, impact_statement=impact_statement,
        status="pending_review",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def validate_problem(
    db: Session, *, problem_id: str, actor_id: str, approved: bool,
    notes: str | None = None, make_public: bool = False,
) -> ProblemStatement:
    row = db.query(ProblemStatement).filter(ProblemStatement.id == problem_id).first()
    if not row:
        raise ProjectError("Problem statement not found.", 404)
    if not project_svc.is_platform_admin(db, actor_id) and not project_svc.is_institution_admin(db, actor_id):
        roles = []
        if not roles:
            raise ProjectError(
                "Only administration may validate problem statements.", 403)

    row.status = "approved" if approved else "rejected"
    row.validated_by = actor_id
    row.validation_notes = notes
    row.validated_at = _now()
    row.rejection_reason = None if approved else notes
    row.is_public = bool(approved and make_public)
    db.commit()
    db.refresh(row)
    return row


def browse_problems(
    db: Session, *, domain: str | None = None, status: str | None = None,
    search: str | None = None, limit: int = 50,
) -> list[ProblemStatement]:
    q = db.query(ProblemStatement).filter(
        ProblemStatement.status.in_(("approved", "under_solution", "addressed")))
    if domain:
        q = q.filter(ProblemStatement.domain == domain)
    if status:
        q = q.filter(ProblemStatement.status == status)
    if search:
        q = q.filter(ProblemStatement.title.ilike(f"%{search}%"))
    return q.order_by(ProblemStatement.created_at.desc()).limit(limit).all()


def claim_problem(db: Session, *, problem_id: str, user_id: str) -> ProblemStatement:
    row = db.query(ProblemStatement).filter(ProblemStatement.id == problem_id).first()
    if not row:
        raise ProjectError("Problem statement not found.", 404)
    if row.status not in ("approved", "under_solution"):
        raise ProjectError("Only approved problems can be claimed.", 409)
    if row.claimed_by and row.claimed_by != user_id:
        raise ProjectError("This problem has already been claimed.", 409)
    row.claimed_by = user_id
    row.claimed_at = row.claimed_at or _now()
    row.status = "under_solution"
    db.commit()
    db.refresh(row)
    return row


def link_project_to_problem(
    db: Session, *, problem_id: str, project_id: str, actor_id: str,
) -> Project:
    row = db.query(ProblemStatement).filter(ProblemStatement.id == problem_id).first()
    if not row:
        raise ProjectError("Problem statement not found.", 404)
    if row.status not in ("approved", "under_solution"):
        raise ProjectError("Only approved problems can be linked to a project.", 409)
    if row.claimed_by and row.claimed_by != actor_id:
        raise ProjectError("This problem is claimed by another student.", 409)

    project = project_svc._require(db, project_id)
    if not (project_svc.is_owner(project, actor_id)
            or project_svc.is_platform_admin(db, actor_id)):
        raise ProjectError("Only the project owner may link a problem.", 403)

    project.linked_problem_id = row.id
    project.origin = "problem_linked"
    row.claimed_by = row.claimed_by or actor_id
    row.claimed_at = row.claimed_at or _now()
    row.status = "under_solution"
    db.commit()
    db.refresh(project)
    return project


def mark_problem_addressed(
    db: Session, *, problem_id: str, actor_id: str, notes: str | None = None,
) -> ProblemStatement:
    row = db.query(ProblemStatement).filter(ProblemStatement.id == problem_id).first()
    if not row:
        raise ProjectError("Problem statement not found.", 404)
    if not project_svc.is_platform_admin(db, actor_id):
        raise ProjectError("Only platform administration may mark a problem addressed.", 403)
    row.status = "addressed"
    row.validation_notes = (row.validation_notes or "") + (
        f"\n[addressed] {notes}" if notes else "\n[addressed]")
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Group J — Innovation challenges
# ============================================================================

def create_challenge(
    db: Session, *, creator_id: str, title: str, description: str | None = None,
    domain: str | None = None, institution_id: str | None = None,
    problem_statement_id: str | None = None,
) -> InnovationChallenge:
    if not (project_svc.is_platform_admin(db, creator_id)
            or project_svc.is_institution_admin(db, creator_id)):
        raise ProjectError("Only institution or platform administration may create challenges.", 403)
    row = InnovationChallenge(
        created_by=creator_id, institution_id=institution_id, title=title,
        description=description, domain=domain,
        problem_statement_id=problem_statement_id, status="draft",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def configure_challenge(
    db: Session, *, challenge_id: str, actor_id: str, rules: str | None = None,
    eligibility: str | None = None, rubric: list | None = None,
    max_team_size: int | None = None, prizes: list | None = None,
    registration_opens_at: datetime | None = None,
    registration_closes_at: datetime | None = None,
    starts_at: datetime | None = None, ends_at: datetime | None = None,
) -> InnovationChallenge:
    row = _require_challenge(db, challenge_id)
    _assert_challenge_admin(db, row, actor_id)
    if starts_at and ends_at and ends_at <= starts_at:
        raise ProjectError("ends_at must be after starts_at.", 400)

    row.rules = rules if rules is not None else row.rules
    row.eligibility = eligibility if eligibility is not None else row.eligibility
    row.rubric = rubric if rubric is not None else row.rubric
    row.max_team_size = max_team_size if max_team_size is not None else row.max_team_size
    row.prizes = prizes if prizes is not None else row.prizes
    row.registration_opens_at = registration_opens_at or row.registration_opens_at
    row.registration_closes_at = registration_closes_at or row.registration_closes_at
    row.starts_at = starts_at or row.starts_at
    row.ends_at = ends_at or row.ends_at
    row.status = "configured"
    db.commit()
    db.refresh(row)
    return row


def publish_challenge(
    db: Session, *, challenge_id: str, actor_id: str,
) -> InnovationChallenge:
    row = _require_challenge(db, challenge_id)
    _assert_challenge_admin(db, row, actor_id)
    if not row.rubric:
        raise ProjectError("A rubric is required before publishing.", 409)
    row.status = "published"
    row.published_at = _now()
    db.commit()
    db.refresh(row)

    from app.services.notification_service import notify_user

    students = (
        db.query(User.id)
        .filter(User.user_type.in_(("student", "solo_learner")), User.account_status == "active")
        .limit(500)
        .all()
    )
    for (user_id,) in students:
        try:
            notify_user(
                db, user_id=user_id,
                subject=f"New innovation challenge: {row.title}",
                text_body=f"A new challenge is open for {row.domain or 'all domains'}.",
                event_key="project.challenge.published",
                source_type="challenge", source_id=row.id,
                link_url=f"/challenges/{row.id}",
            )
        except Exception:
            continue
    return row


def register_for_challenge(
    db: Session, *, challenge_id: str, user_id: str,
) -> ChallengeRegistration:
    row = _require_challenge(db, challenge_id)
    if row.status not in ("published", "active"):
        raise ProjectError("This challenge is not open for registration.", 409)
    now = _now()
    if row.registration_closes_at and now > row.registration_closes_at:
        raise ProjectError("Registration has closed.", 409)

    existing = (
        db.query(ChallengeRegistration)
        .filter(
            ChallengeRegistration.challenge_id == challenge_id,
            ChallengeRegistration.user_id == user_id,
        )
        .first()
    )
    if existing:
        return existing
    reg = ChallengeRegistration(challenge_id=challenge_id, user_id=user_id, status="registered")
    db.add(reg)
    db.commit()
    db.refresh(reg)
    return reg


def create_challenge_team(
    db: Session, *, challenge_id: str, leader_id: str, name: str,
    description: str | None = None, project_id: str | None = None,
) -> ChallengeTeam:
    row = _require_challenge(db, challenge_id)
    if row.status not in ("published", "active"):
        raise ProjectError("This challenge is not open.", 409)
    if project_id:
        project_svc.assert_can_manage(db, project_svc._require(db, project_id), leader_id)

    team = ChallengeTeam(
        challenge_id=challenge_id, name=name, leader_id=leader_id,
        project_id=project_id, description=description, status="registered",
    )
    db.add(team)
    db.flush()
    db.add(ChallengeTeamMember(team_id=team.id, user_id=leader_id, role="leader"))
    link_reg = (
        db.query(ChallengeRegistration)
        .filter(
            ChallengeRegistration.challenge_id == challenge_id,
            ChallengeRegistration.user_id == leader_id,
        )
        .first()
    )
    if link_reg:
        link_reg.team_id = team.id
    db.commit()
    db.refresh(team)
    return team


def join_challenge_team(
    db: Session, *, team_id: str, user_id: str, role: str | None = None,
) -> ChallengeTeamMember:
    team = db.query(ChallengeTeam).filter(ChallengeTeam.id == team_id).first()
    if not team:
        raise ProjectError("Challenge team not found.", 404)
    challenge = _require_challenge(db, team.challenge_id)
    if challenge.max_team_size:
        count = db.query(ChallengeTeamMember).filter(
            ChallengeTeamMember.team_id == team_id).count()
        if count >= challenge.max_team_size:
            raise ProjectError("This team is full.", 409)
    existing = (
        db.query(ChallengeTeamMember)
        .filter(ChallengeTeamMember.team_id == team_id, ChallengeTeamMember.user_id == user_id)
        .first()
    )
    if existing:
        return existing
    row = ChallengeTeamMember(team_id=team_id, user_id=user_id, role=role)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def submit_to_challenge(
    db: Session, *, challenge_id: str, team_id: str, actor_id: str, title: str,
    summary: str | None = None, artifacts: list | None = None,
) -> ChallengeSubmission:
    challenge = _require_challenge(db, challenge_id)
    if challenge.status not in ("published", "active", "evaluating"):
        raise ProjectError("This challenge is not accepting submissions.", 409)
    team = db.query(ChallengeTeam).filter(ChallengeTeam.id == team_id).first()
    if not team or team.challenge_id != challenge_id:
        raise ProjectError("Challenge team not found for this challenge.", 404)
    if team.leader_id != actor_id and not project_svc.is_platform_admin(db, actor_id):
        member = (
            db.query(ChallengeTeamMember)
            .filter(ChallengeTeamMember.team_id == team_id, ChallengeTeamMember.user_id == actor_id)
            .first()
        )
        if not member:
            raise ProjectError("Only registered team members may submit.", 403)

    row = ChallengeSubmission(
        challenge_id=challenge_id, team_id=team_id, project_id=team.project_id,
        title=title, summary=summary, artifacts=artifacts or [], status="submitted",
    )
    db.add(row)
    challenge.status = "evaluating"
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Group L — Expert evaluation
# ============================================================================

def invite_expert(
    db: Session, *, challenge_id: str, actor_id: str, expert_user_id: str,
    panel_role: str = "expert", expertise: str | None = None,
) -> ChallengeExpert:
    challenge = _require_challenge(db, challenge_id)
    _assert_challenge_admin(db, challenge, actor_id)
    if panel_role not in ("chair", "expert", "observer"):
        raise ProjectError("Invalid panel role.", 400)
    if not db.query(User).filter(User.id == expert_user_id).first():
        raise ProjectError("User not found.", 404)

    existing = (
        db.query(ChallengeExpert)
        .filter(
            ChallengeExpert.challenge_id == challenge_id,
            ChallengeExpert.expert_user_id == expert_user_id,
        )
        .first()
    )
    if existing:
        return existing

    row = ChallengeExpert(
        challenge_id=challenge_id, expert_user_id=expert_user_id,
        panel_role=panel_role, invited_by=actor_id, expertise=expertise,
        status="invited",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    from app.services.notification_service import notify_user

    notify_user(
        db, user_id=expert_user_id,
        subject=f"You are invited to the {challenge.title} expert panel",
        text_body="Please accept or decline the panel invitation.",
        event_key="project.challenge.expert_invited",
        source_type="challenge", source_id=challenge.id,
    )
    return row


def respond_expert_invitation(
    db: Session, *, expert_id: str, actor_id: str, accept: bool,
) -> ChallengeExpert:
    row = db.query(ChallengeExpert).filter(ChallengeExpert.id == expert_id).first()
    if not row:
        raise ProjectError("Panel invitation not found.", 404)
    if row.expert_user_id != actor_id:
        raise ProjectError("This invitation belongs to another expert.", 403)
    row.status = "accepted" if accept else "declined"
    db.commit()
    db.refresh(row)
    return row


def submit_expert_review(
    db: Session, *, submission_id: str, actor_id: str, criteria: list,
    comments: str | None = None,
) -> ChallengeExpertReview:
    submission = (
        db.query(ChallengeSubmission).filter(ChallengeSubmission.id == submission_id).first()
    )
    if not submission:
        raise ProjectError("Challenge submission not found.", 404)
    panelist = (
        db.query(ChallengeExpert)
        .filter(
            ChallengeExpert.challenge_id == submission.challenge_id,
            ChallengeExpert.expert_user_id == actor_id,
            ChallengeExpert.status == "accepted",
        )
        .first()
    )
    if not panelist:
        raise ProjectError("You are not an accepted panelist for this challenge.", 403)

    total = float(sum(float(c.get("score", 0)) for c in criteria))
    row = ChallengeExpertReview(
        challenge_id=submission.challenge_id, submission_id=submission_id,
        expert_user_id=actor_id, criteria=criteria, score=total,
        max_score=float(sum(float(c.get("max", 0)) for c in criteria)),
        comments=comments, status="completed",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def aggregate_challenge_scores(db: Session, *, challenge_id: str) -> list[dict]:
    challenge = _require_challenge(db, challenge_id)
    results = []
    for submission in (
        db.query(ChallengeSubmission)
        .filter(ChallengeSubmission.challenge_id == challenge_id)
        .all()
    ):
        reviews = (
            db.query(ChallengeExpertReview)
            .filter(
                ChallengeExpertReview.submission_id == submission.id,
                ChallengeExpertReview.status == "completed",
            )
            .all()
        )
        if not reviews:
            results.append({
                "submission_id": submission.id, "team_id": submission.team_id,
                "average": None, "reviewers": 0,
            })
            continue
        average = sum(float(r.score or 0) for r in reviews) / len(reviews)
        submission.score = average
        results.append({
            "submission_id": submission.id, "team_id": submission.team_id,
            "average": round(average, 2), "reviewers": len(reviews),
        })
    challenge.status = "completed"
    db.commit()
    results.sort(key=lambda r: (r["average"] is None, -(r["average"] or 0)))
    return results


# ============================================================================
# Group K — Testing
# ============================================================================

def create_test_plan(
    db: Session, *, project_id: str, actor_id: str, title: str,
    objectives: str | None = None, test_cases: list | None = None,
    environment: str | None = None,
) -> ProjectTestPlan:
    project = project_svc._require(db, project_id)
    if not project_svc.member_of(db, project_id, actor_id):
        raise ProjectError("Only team members may create a test plan.", 403)
    row = ProjectTestPlan(
        project_id=project_id, created_by=actor_id, title=title,
        objectives=objectives, test_cases=test_cases or [],
        environment=environment, status="draft",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def execute_test_run(
    db: Session, *, project_id: str, actor_id: str, test_plan_id: str | None,
    results: list, notes: str | None = None,
) -> ProjectTestRun:
    project = project_svc._require(db, project_id)
    if not project_svc.member_of(db, project_id, actor_id):
        raise ProjectError("Only team members may execute tests.", 403)

    passed = sum(1 for r in results if r.get("status") == "passed")
    failed = sum(1 for r in results if r.get("status") == "failed")
    blocked = sum(1 for r in results if r.get("status") == "blocked")
    row = ProjectTestRun(
        project_id=project_id, test_plan_id=test_plan_id, executed_by=actor_id,
        results=results, passed=passed, failed=failed, blocked=blocked,
        notes=notes, status="completed",
    )
    db.add(row)
    project.last_activity_at = _now()
    db.commit()
    db.refresh(row)
    return row


def list_test_runs(db: Session, *, project_id: str, viewer_id: str) -> list[ProjectTestRun]:
    project = project_svc._require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    return (
        db.query(ProjectTestRun)
        .filter(ProjectTestRun.project_id == project_id)
        .order_by(ProjectTestRun.created_at.desc())
        .all()
    )


# ============================================================================
# Group M — Awards
# ============================================================================

def issue_award(
    db: Session, *, actor_id: str, title: str, award_type: str,
    project_id: str | None = None, challenge_id: str | None = None,
    team_id: str | None = None, recipient_user_id: str | None = None,
    description: str | None = None, position: str | None = None,
) -> ProjectAward:
    if not (project_svc.is_platform_admin(db, actor_id)
            or project_svc.is_institution_admin(db, actor_id)):
        raise ProjectError("Only administration may issue awards.", 403)
    if project_id:
        project_svc._require(db, project_id)
    if challenge_id:
        _require_challenge(db, challenge_id)

    row = ProjectAward(
        project_id=project_id, challenge_id=challenge_id, team_id=team_id,
        recipient_user_id=recipient_user_id, award_type=award_type, title=title,
        description=description, position=position,
        verification_code=_new_code("AW"), status="issued",
        issued_by=actor_id, issued_at=_now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    if recipient_user_id:
        from app.services.notification_service import notify_user

        notify_user(
            db, user_id=recipient_user_id,
            subject=f"Award issued: {title}",
            text_body=f"Verification code: {row.verification_code}",
            event_key="project.award.issued",
            source_type="award", source_id=row.id,
        )
    return row


def verify_award(
    db: Session, *, code: str, requester_id: str | None = None,
    verifier_name: str | None = None,
) -> dict:
    row = db.query(ProjectAward).filter(ProjectAward.verification_code == code).first()
    if not row:
        return {"valid": False, "reason": "Unknown verification code."}

    result = "valid" if row.status in ("issued", "verified") else "revoked"
    db.add(AwardVerificationRecord(
        award_id=row.id, requested_by=requester_id, verifier_name=verifier_name,
        method="code", result=result,
    ))
    if row.status == "issued":
        row.status = "verified"
    db.commit()
    return {
        "valid": result == "valid",
        "award_id": row.id,
        "title": row.title,
        "award_type": row.award_type,
        "status": row.status,
        "issued_at": row.issued_at,
        "recipient_user_id": row.recipient_user_id,
    }


def revoke_award(
    db: Session, *, award_id: str, actor_id: str, reason: str,
) -> ProjectAward:
    row = db.query(ProjectAward).filter(ProjectAward.id == award_id).first()
    if not row:
        raise ProjectError("Award not found.", 404)
    if not project_svc.is_platform_admin(db, actor_id):
        raise ProjectError("Only platform administration may revoke an award.", 403)
    row.status = "revoked"
    row.revoked_reason = reason
    db.commit()
    db.refresh(row)
    return row


def award_history(
    db: Session, *, user_id: str | None = None, project_id: str | None = None,
) -> list[ProjectAward]:
    q = db.query(ProjectAward)
    if user_id:
        q = q.filter(ProjectAward.recipient_user_id == user_id)
    if project_id:
        q = q.filter(ProjectAward.project_id == project_id)
    return q.order_by(ProjectAward.issued_at.desc()).all()


# ============================================================================
# Group N — Incubation
# ============================================================================

def refer_to_incubation(
    db: Session, *, project_id: str, actor_id: str, program_name: str,
    program_type: str | None = None, rationale: str | None = None,
    milestones: list | None = None, external_contact: str | None = None,
) -> IncubationReferral:
    project = project_svc._require(db, project_id)
    if not (project_svc.is_supervisor(project, actor_id)
            or project_svc.is_platform_admin(db, actor_id)
            or project_svc.is_institution_admin(db, actor_id)):
        raise ProjectError("Only a supervisor or administrator may refer a project.", 403)
    if project.status not in ("completed", "submitted", "active"):
        raise ProjectError("Only active, submitted or completed projects can be referred.", 409)

    row = IncubationReferral(
        project_id=project_id, referred_by=actor_id, program_name=program_name,
        program_type=program_type, rationale=rationale, milestones=milestones or [],
        external_contact=external_contact, status="referred",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.incubation.referred",
        subject=f"{project.title} referred to {program_name}",
        recipients=pnotify.team_ids(db, project),
        body=rationale or "Your project has been referred for incubation support.",
    )
    return row


def update_incubation_milestone(
    db: Session, *, referral_id: str, actor_id: str, milestone_index: int,
    status: str, notes: str | None = None,
) -> IncubationReferral:
    row = db.query(IncubationReferral).filter(IncubationReferral.id == referral_id).first()
    if not row:
        raise ProjectError("Incubation referral not found.", 404)
    project = project_svc._require(db, row.project_id)
    if not (project_svc.is_supervisor(project, actor_id)
            or project_svc.is_platform_admin(db, actor_id)
            or project_svc.member_of(db, project.id, actor_id)):
        raise ProjectError("Not permitted to update this referral.", 403)

    milestones = list(row.milestones or [])
    if milestone_index < 0 or milestone_index >= len(milestones):
        raise ProjectError("Milestone index out of range.", 404)
    entry = milestones[milestone_index]
    if isinstance(entry, dict):
        entry["status"] = status
        if notes:
            entry["notes"] = notes
    else:
        milestones[milestone_index] = {"title": entry, "status": status, "notes": notes}
    row.milestones = milestones

    if all(isinstance(m, dict) and m.get("status") == "completed" for m in milestones):
        row.status = "active"
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Helpers
# ============================================================================

def _require_challenge(db: Session, challenge_id: str) -> InnovationChallenge:
    row = db.query(InnovationChallenge).filter(InnovationChallenge.id == challenge_id).first()
    if not row:
        raise ProjectError("Challenge not found.", 404)
    return row


def _assert_challenge_admin(db: Session, challenge: InnovationChallenge, actor_id: str) -> None:
    if project_svc.is_platform_admin(db, actor_id):
        return
    if project_svc.is_institution_admin(db, actor_id):
        return
    if challenge.created_by == actor_id:
        return
    raise ProjectError("Only the challenge organiser or administration may do this.", 403)


def _new_code(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(6).upper()}"
