"""
Module 006 — AI in projects (Group P).

Seven AI services: idea generation, planning, documentation review, code
suggestions, test suggestions, presentation building and progress
summaries. Every call consumes one request from the caller's AI pass and
never decides anything on its own.
"""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models.project import Project, ProjectDocumentation, ProjectMilestone
from app.services import ai_allowance_service as allowance
from app.services import ai_assistance_service as ai
from app.services import project_service as project_svc
from app.services.project_service import ProjectError

AI_LABEL = "AI-generated"


def _guard(db: Session, user_id: str, feature: str, *, source_type: str,
           source_id: str) -> str:
    """
    Check the allowance, run the caller's AI call, and refund on
    platform-side failure. Returns the log id (kept for refunds).

    An exhausted allowance surfaces as a project error so the API layer
    returns the allowance status code instead of a 500.
    """
    try:
        log = allowance.consume(
            db, user_id, feature=feature, source_type=source_type,
            source_id=source_id)
    except allowance.AIAllowanceError as exc:
        raise ProjectError(
            getattr(exc, "message", str(exc)),
            getattr(exc, "status_code", 402),
        ) from exc
    return log.id


def _finish(db: Session, log_id: str, *, failure: str | None = None) -> None:
    if failure is not None:
        allowance.refund(db, log_id, reason=failure)


def _require_project(db: Session, project_id: str, user_id: str) -> Project:
    project = project_svc._require(db, project_id)
    project_svc.assert_can_view(db, project, user_id)
    return project


def _chat(db: Session, *, log_id: str, prompt: str, system: str) -> str:
    try:
        result = ai.chat_completion(
            [{"role": "system", "content": system},
             {"role": "user", "content": prompt}],
        )
    except Exception as exc:
        _finish(db, log_id, failure=str(exc))
        raise ProjectError(f"AI provider error: {exc}", 502)
    if not result:
        _finish(db, log_id, failure="empty response")
        raise ProjectError("AI provider returned no content.", 502)
    return result


# ============================================================================
# P1 — Idea generation
# ============================================================================

def suggest_ideas(
    db: Session, *, user_id: str, domain: str | None = None,
    interests: str | None = None, count: int = 5,
) -> dict:
    log_id = _guard(db, user_id, "project.ideas",
                    source_type="project", source_id=user_id)
    prompt = (
        f"Suggest {count} student project ideas.\n"
        f"Domain: {domain or 'any'}\nInterests: {interests or 'not specified'}\n"
        "For each give a title, one-sentence problem, and a suggested project type "
        "(academic|innovation|research|community)."
    )
    text = _chat(db, log_id=log_id, prompt=prompt,
                 system="You help university students scope practical projects. "
                        "Be concrete and concise.")
    return {"label": AI_LABEL, "domain": domain, "ideas": text}


# ============================================================================
# P2 — Planning
# ============================================================================

def plan_project(db: Session, *, project_id: str, user_id: str) -> dict:
    project = _require_project(db, project_id, user_id)
    log_id = _guard(db, user_id, "project.plan",
                    source_type="project", source_id=project_id)
    prompt = (
        f"Project: {project.title}\nType: {project.project_type}\n"
        f"Description: {project.description or 'n/a'}\n"
        "Produce a milestone plan: 4-6 milestones with deliverables and suggested "
        "durations. Return plain text."
    )
    text = _chat(db, log_id=log_id, prompt=prompt,
                 system="You are a project planning assistant.")
    return {"label": AI_LABEL, "plan": text}


# ============================================================================
# P3 — Documentation review
# ============================================================================

def review_documentation(
    db: Session, *, documentation_id: str, user_id: str,
) -> dict:
    doc = (
        db.query(ProjectDocumentation)
        .filter(ProjectDocumentation.id == documentation_id)
        .first()
    )
    if not doc:
        raise ProjectError("Documentation not found.", 404)
    _require_project(db, doc.project_id, user_id)

    log_id = _guard(db, user_id, "project.review",
                    source_type="documentation", source_id=documentation_id)
    prompt = (
        f"Section: {doc.section}\n\n{doc.content or ''}\n\n"
        "Give a short structured review: strengths, gaps, three concrete "
        "improvements. Do not rewrite the section."
    )
    text = _chat(db, log_id=log_id, prompt=prompt,
                 system="You review student project documentation constructively.")
    return {"label": AI_LABEL, "review": text}


# ============================================================================
# P4 — Code suggestions
# ============================================================================

def suggest_code(
    db: Session, *, project_id: str, user_id: str, question: str,
    language: str | None = None,
) -> dict:
    _require_project(db, project_id, user_id)
    log_id = _guard(db, user_id, "project.code",
                    source_type="project", source_id=project_id)
    prompt = f"Language: {language or 'unspecified'}\nTask: {question}"
    text = _chat(db, log_id=log_id, prompt=prompt,
                 system="You give short, correct, explained code suggestions to students. "
                        "Prefer clarity over cleverness.")
    return {"label": AI_LABEL, "suggestion": text}


# ============================================================================
# P5 — Test suggestions
# ============================================================================

def suggest_tests(
    db: Session, *, project_id: str, user_id: str, description: str,
) -> dict:
    _require_project(db, project_id, user_id)
    log_id = _guard(db, user_id, "project.tests",
                    source_type="project", source_id=project_id)
    prompt = (
        f"What is being tested: {description}\n"
        "Produce a test plan with 6-10 cases: id, scenario, steps, expected result."
    )
    text = _chat(db, log_id=log_id, prompt=prompt,
                 system="You design test plans for student projects.")
    return {"label": AI_LABEL, "test_plan": text}


# ============================================================================
# P6 — Presentation
# ============================================================================

def build_presentation(db: Session, *, project_id: str, user_id: str) -> dict:
    project = _require_project(db, project_id, user_id)
    log_id = _guard(db, user_id, "project.presentation",
                    source_type="project", source_id=project_id)
    milestones = (
        db.query(ProjectMilestone)
        .filter(ProjectMilestone.project_id == project_id)
        .all()
    )
    prompt = (
        f"Project: {project.title}\nDescription: {project.description or 'n/a'}\n"
        f"Milestones: {', '.join(m.title for m in milestones) or 'none'}\n"
        "Produce a 7-slide pitch outline: slide title plus 3 bullet points each."
    )
    text = _chat(db, log_id=log_id, prompt=prompt,
                 system="You build concise student project pitch decks.")
    return {"label": AI_LABEL, "outline": text}


# ============================================================================
# P7 — Progress summary
# ============================================================================

def summarize_progress(db: Session, *, project_id: str, user_id: str) -> dict:
    from app.models.project import ProjectProgressUpdate, ProjectTask

    project = _require_project(db, project_id, user_id)
    log_id = _guard(db, user_id, "project.summary",
                    source_type="project", source_id=project_id)

    milestones = db.query(ProjectMilestone).filter(
        ProjectMilestone.project_id == project_id).all()
    tasks = db.query(ProjectTask).filter(ProjectTask.project_id == project_id).all()
    updates = (
        db.query(ProjectProgressUpdate)
        .filter(ProjectProgressUpdate.project_id == project_id)
        .order_by(ProjectProgressUpdate.created_at.desc())
        .limit(20)
        .all()
    )
    payload = {
        "status": project.status,
        "milestones": [{"title": m.title, "status": m.status} for m in milestones],
        "tasks": {"total": len(tasks),
                  "completed": sum(1 for t in tasks if t.status == "completed")},
        "recent_updates": [u.content[:200] for u in updates],
    }
    text = _chat(
        db, log_id=log_id,
        prompt=json.dumps(payload, indent=2) + "\n\nWrite a short factual progress summary.",
        system="You summarise project status objectively without praise or judgement.",
    )
    return {"label": AI_LABEL, "summary": text, "stats": payload}
