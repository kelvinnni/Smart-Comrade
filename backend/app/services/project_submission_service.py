"""
Module 006 — submissions (Group F) and evaluation (Group G).

Submission lifecycle: draft → marked_for_evaluation → locked →
(resubmitted). Evaluation lifecycle: assigned → in_progress → completed →
appealed → corrected | confirmed.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.project import (
    Project, ProjectEvaluation, ProjectSubmission,
)
from app.services import project_notification_service as pnotify
from app.services import project_service as project_svc
from app.services.project_service import ProjectError


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _require(db: Session, project_id: str) -> Project:
    return project_svc._require(db, project_id)


def _member_or_manage(db: Session, project: Project, user_id: str) -> None:
    if (project_svc.member_of(db, project.id, user_id)
            or project_svc.is_owner(project, user_id)
            or project_svc.is_supervisor(project, user_id)):
        return
    raise ProjectError("Only project members, the owner or the supervisor may do this.", 403)


# ============================================================================
# F1 — Draft submissions
# ============================================================================

def create_draft(
    db: Session, *, project_id: str, author_id: str, files: list | None = None,
    documentation_links: list | None = None, notes: str | None = None,
) -> ProjectSubmission:
    project = _require(db, project_id)
    _member_or_manage(db, project, author_id)
    if project.status in ("archived", "cancelled"):
        raise ProjectError("This project can no longer accept submissions.", 409)

    latest = (
        db.query(ProjectSubmission)
        .filter(ProjectSubmission.project_id == project_id)
        .order_by(ProjectSubmission.version.desc())
        .first()
    )
    version = (latest.version + 1) if latest else 1

    row = ProjectSubmission(
        project_id=project_id, submitted_by=author_id, version=version,
        status="draft", files=files or [], documentation_links=documentation_links or [],
        notes=notes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    project.last_activity_at = _now()
    db.commit()
    return row


def update_draft(
    db: Session, *, submission_id: str, actor_id: str, changes: dict,
) -> ProjectSubmission:
    row = _require_submission(db, submission_id)
    project = _require(db, row.project_id)
    _member_or_manage(db, project, actor_id)
    if row.status != "draft":
        raise ProjectError("Only draft submissions can be edited.", 409)

    for field in ("files", "documentation_links", "notes"):
        if field in changes and changes[field] is not None:
            setattr(row, field, changes[field])
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# F2 — Mark for evaluation
# ============================================================================

def mark_submission(
    db: Session, *, submission_id: str, actor_id: str, reason: str | None = None,
) -> ProjectSubmission:
    row = _require_submission(db, submission_id)
    project = _require(db, row.project_id)
    project_svc.assert_can_manage(db, project, actor_id)
    if row.status not in ("draft", "resubmitted"):
        raise ProjectError("Only draft or resubmitted submissions can be marked.", 409)

    # Demote any earlier marked submission for this project to draft.
    for other in (
        db.query(ProjectSubmission)
        .filter(
            ProjectSubmission.project_id == project.id,
            ProjectSubmission.id != row.id,
            ProjectSubmission.status.in_(("marked_for_evaluation", "locked")),
        )
        .all()
    ):
        other.status = "draft"

    row.status = "marked_for_evaluation"
    row.marked_by = actor_id
    row.marked_at = _now()
    row.marking_reason = reason
    project.status = "submitted" if project.status == "active" else project.status
    project.last_activity_at = _now()
    db.commit()
    db.refresh(row)

    recipients = pnotify.team_ids(db, project)
    if project.supervisor_id:
        recipients.append(project.supervisor_id)
    pnotify.emit(
        db, project=project, event_key="project.submission.marked",
        subject=f"{project.title}: submission marked for evaluation",
        recipients=recipients,
        body=reason or f"Version {row.version} is now the submission under evaluation.",
        link_url=f"/projects/{project.id}/submissions/{row.id}",
    )
    return row


# ============================================================================
# F3 — Lock
# ============================================================================

def lock_submission(
    db: Session, *, submission_id: str, actor_id: str,
) -> ProjectSubmission:
    row = _require_submission(db, submission_id)
    project = _require(db, row.project_id)
    project_svc.assert_can_manage(db, project, actor_id)
    if row.status != "marked_for_evaluation":
        raise ProjectError("Only a marked submission can be locked.", 409)
    row.status = "locked"
    row.locked_by = actor_id
    row.locked_at = _now()
    db.commit()
    db.refresh(row)
    pnotify.emit(
        db, project=project, event_key="project.submission.locked",
        subject=f"{project.title}: submission locked",
        recipients=pnotify.team_ids(db, project),
        body="The submission under evaluation is now read-only.",
    )
    return row


# ============================================================================
# F4 — Resubmission
# ============================================================================

def resubmit(
    db: Session, *, project_id: str, actor_id: str, reason: str,
    files: list | None = None, documentation_links: list | None = None,
    notes: str | None = None,
) -> ProjectSubmission:
    if not reason or len(reason.strip()) < 5:
        raise ProjectError("A resubmission reason is required.", 400)
    project = _require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    previous = (
        db.query(ProjectSubmission)
        .filter(ProjectSubmission.project_id == project_id)
        .order_by(ProjectSubmission.version.desc())
        .first()
    )
    if not previous:
        raise ProjectError("There is nothing to resubmit.", 404)

    new = ProjectSubmission(
        project_id=project_id, submitted_by=actor_id, version=previous.version + 1,
        status="resubmitted", files=files or previous.files or [],
        documentation_links=documentation_links or previous.documentation_links or [],
        notes=notes, resubmission_reason=reason,
    )
    db.add(new)
    db.flush()
    previous.superseded_by = new.id

    # Any evaluation attached to the superseded submission is reset.
    for evaluation in (
        db.query(ProjectEvaluation)
        .filter(ProjectEvaluation.submission_id == previous.id)
        .all()
    ):
        evaluation.status = "in_progress"

    project.status = "active"
    project.last_activity_at = _now()
    db.commit()
    db.refresh(new)

    pnotify.emit(
        db, project=project, event_key="project.resubmission",
        subject=f"{project.title}: resubmitted",
        recipients=pnotify.owner_and_supervisor(project),
        body=f"Reason: {reason}",
    )
    return new


def submission_history(db: Session, *, project_id: str, viewer_id: str) -> list[dict]:
    project = _require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    rows = (
        db.query(ProjectSubmission)
        .filter(ProjectSubmission.project_id == project_id)
        .order_by(ProjectSubmission.version.desc())
        .all()
    )
    return [
        {
            "id": r.id, "version": r.version, "status": r.status,
            "submitted_by": r.submitted_by, "created_at": r.created_at,
            "marked_at": r.marked_at, "locked_at": r.locked_at,
            "superseded_by": r.superseded_by,
        }
        for r in rows
    ]


def _require_submission(db: Session, submission_id: str) -> ProjectSubmission:
    row = db.query(ProjectSubmission).filter(ProjectSubmission.id == submission_id).first()
    if not row:
        raise ProjectError("Submission not found.", 404)
    return row


# ============================================================================
# G1 — Assign evaluator
# ============================================================================

DEFAULT_RUBRIC: dict[str, list[dict]] = {
    "academic": [
        {"criterion": "objectives", "max": 20},
        {"criterion": "methodology", "max": 30},
        {"criterion": "analysis", "max": 30},
        {"criterion": "documentation", "max": 20},
    ],
    "innovation": [
        {"criterion": "originality", "max": 30},
        {"criterion": "feasibility", "max": 25},
        {"criterion": "impact", "max": 25},
        {"criterion": "implementation", "max": 20},
    ],
    "research": [
        {"criterion": "research_question", "max": 20},
        {"criterion": "methodology", "max": 30},
        {"criterion": "findings", "max": 30},
        {"criterion": "analysis", "max": 20},
    ],
    "community": [
        {"criterion": "need_assessment", "max": 25},
        {"criterion": "intervention", "max": 25},
        {"criterion": "impact", "max": 30},
        {"criterion": "sustainability", "max": 20},
    ],
}


def default_rubric(project_type: str) -> list[dict]:
    return DEFAULT_RUBRIC.get(project_type, DEFAULT_RUBRIC["academic"])


def assign_evaluator(
    db: Session, *, project_id: str, actor_id: str, evaluator_id: str,
    submission_id: str | None = None, rubric: list | None = None,
) -> ProjectEvaluation:
    project = _require(db, project_id)
    if not (project_svc.is_supervisor(project, actor_id)
            or project_svc.is_platform_admin(db, actor_id)
            or project_svc.is_institution_admin(db, actor_id)):
        raise ProjectError("Only a supervisor, institution admin or platform admin may assign evaluators.", 403)

    submission = (
        db.query(ProjectSubmission).filter(ProjectSubmission.id == submission_id).first()
        if submission_id else
        db.query(ProjectSubmission)
        .filter(
            ProjectSubmission.project_id == project_id,
            ProjectSubmission.status.in_(("marked_for_evaluation", "locked")),
        )
        .order_by(ProjectSubmission.version.desc())
        .first()
    )
    if not submission:
        raise ProjectError("There is no marked submission to evaluate.", 409)

    existing = (
        db.query(ProjectEvaluation)
        .filter(
            ProjectEvaluation.project_id == project_id,
            ProjectEvaluation.submission_id == submission.id,
            ProjectEvaluation.evaluator_id == evaluator_id,
        )
        .first()
    )
    if existing:
        return existing

    rubric = rubric or default_rubric(project.project_type)
    row = ProjectEvaluation(
        project_id=project_id, submission_id=submission.id,
        evaluator_id=evaluator_id, rubric=rubric, status="assigned",
        max_score=float(sum(c.get("max", 0) for c in rubric)),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.evaluation.assigned",
        subject=f"You have been assigned to evaluate {project.title}",
        recipients=[evaluator_id],
        body="A project submission is awaiting your evaluation.",
        link_url=f"/projects/{project.id}/evaluations/{row.id}",
    )
    return row


# ============================================================================
# G2 — Submit evaluation
# ============================================================================

def submit_evaluation(
    db: Session, *, evaluation_id: str, actor_id: str, criteria: list,
    feedback: str | None = None, decision: str | None = None,
) -> ProjectEvaluation:
    row = db.query(ProjectEvaluation).filter(ProjectEvaluation.id == evaluation_id).first()
    if not row:
        raise ProjectError("Evaluation not found.", 404)
    project = _require(db, row.project_id)
    if row.evaluator_id != actor_id and not project_svc.is_platform_admin(db, actor_id):
        raise ProjectError("Only the assigned evaluator may submit this evaluation.", 403)
    if row.status in ("completed", "confirmed") and decision == "finalize":
        raise ProjectError("This evaluation has already been completed.", 409)

    max_by_key = {c.get("criterion"): float(c.get("max", 0)) for c in (row.rubric or [])}
    total = 0.0
    scored: list[dict] = []
    for entry in criteria:
        key = entry.get("criterion")
        score = float(entry.get("score", 0))
        cap = max_by_key.get(key)
        if cap is not None and score > cap:
            raise ProjectError(f"Score for '{key}' exceeds the maximum of {cap}.", 400)
        total += score
        scored.append({"criterion": key, "score": score, "comment": entry.get("comment")})

    row.rubric = scored
    row.score = total
    row.feedback = feedback
    row.decision = decision or ("completed" if total >= (row.max_score or 0) * 0.5 else "resubmit")
    row.status = "completed"
    row.evaluated_at = _now()

    if row.decision in ("completed", "pass"):
        project.status = "completed"
        project.portfolio_eligible = True
        project.completion_confirmed_at = _now()
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.evaluation.completed",
        subject=f"Evaluation recorded for {project.title}",
        recipients=pnotify.team_ids(db, project),
        body=f"Score: {row.score:.1f}/{row.max_score or 0:.0f}. {row.feedback or ''}".strip(),
        link_url=f"/projects/{project.id}/evaluations/{row.id}",
    )
    return row


# ============================================================================
# G4 — Appeals
# ============================================================================

def appeal_evaluation(
    db: Session, *, evaluation_id: str, actor_id: str, reason: str,
    panel: list | None = None,
) -> ProjectEvaluation:
    if not reason or len(reason.strip()) < 10:
        raise ProjectError("A detailed appeal reason is required.", 400)
    row = db.query(ProjectEvaluation).filter(ProjectEvaluation.id == evaluation_id).first()
    if not row:
        raise ProjectError("Evaluation not found.", 404)
    project = _require(db, row.project_id)
    if not (project_svc.member_of(db, project.id, actor_id)
            or project_svc.is_owner(project, actor_id)):
        raise ProjectError("Only project members may appeal an evaluation.", 403)
    if row.status != "completed":
        raise ProjectError("Only completed evaluations can be appealed.", 409)

    row.status = "appealed"
    row.appeal_reason = reason
    row.appealed_by = actor_id
    row.appeal_status = "submitted"
    row.appeal_panel = panel or []
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.evaluation.appealed",
        subject=f"Appeal filed for {project.title}",
        recipients=[r for r in [row.evaluator_id, *pnotify.owner_and_supervisor(project)] if r],
        body=reason,
    )
    return row


def resolve_appeal(
    db: Session, *, evaluation_id: str, actor_id: str, outcome: str,
    corrected_score: float | None = None, notes: str | None = None,
) -> ProjectEvaluation:
    if outcome not in ("confirmed", "corrected"):
        raise ProjectError("Outcome must be 'confirmed' or 'corrected'.", 400)
    row = db.query(ProjectEvaluation).filter(ProjectEvaluation.id == evaluation_id).first()
    if not row:
        raise ProjectError("Evaluation not found.", 404)
    project = _require(db, row.project_id)
    if not (project_svc.is_platform_admin(db, actor_id)
            or project_svc.is_institution_admin(db, actor_id)):
        raise ProjectError("Only platform or institution administration may decide appeals.", 403)
    if row.status != "appealed":
        raise ProjectError("This evaluation is not under appeal.", 409)
    if row.evaluator_id == actor_id:
        raise ProjectError("The original evaluator may not decide the appeal.", 403)

    row.status = "corrected" if outcome == "corrected" else "confirmed"
    row.appeal_status = outcome
    row.appeal_outcome = notes
    if outcome == "corrected" and corrected_score is not None:
        if row.max_score is not None and corrected_score > float(row.max_score):
            raise ProjectError("Corrected score exceeds the rubric maximum.", 400)
        row.appeal_corrected_score = corrected_score
        row.score = corrected_score
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.evaluation.appeal_decided",
        subject=f"Appeal {outcome} for {project.title}",
        recipients=pnotify.team_ids(db, project),
        body=notes or f"The appeal was {outcome}.",
    )
    return row


def evaluation_records(db: Session, *, project_id: str, viewer_id: str) -> list[dict]:
    project = _require(db, project_id)
    # Only supervisors / admins see evaluations; the team sees the outcome.
    is_staff = (project_svc.is_supervisor(project, viewer_id)
                or project_svc.is_platform_admin(db, viewer_id)
                or project_svc.is_institution_admin(db, viewer_id))
    if not is_staff:
        project_svc.assert_can_view(db, project, viewer_id)

    rows = (
        db.query(ProjectEvaluation)
        .filter(ProjectEvaluation.project_id == project_id)
        .order_by(ProjectEvaluation.created_at.desc())
        .all()
    )
    out: list[dict] = []
    for r in rows:
        entry = {
            "id": r.id, "status": r.status, "score": float(r.score) if r.score is not None else None,
            "max_score": float(r.max_score) if r.max_score is not None else None,
            "decision": r.decision, "evaluated_at": r.evaluated_at,
        }
        if is_staff:
            entry.update({
                "evaluator_id": r.evaluator_id, "rubric": r.rubric,
                "feedback": r.feedback, "appeal_status": r.appeal_status,
            })
        out.append(entry)
    return out
