"""
Module 006 — cross-cutting services.

Q1 notification emitter, Q3 audit logger and the consent helper shared by
the project services. Notifications are delivered through Communication
(007) via ``notification_service``; the module never talks to a transport
directly.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.project import Project, ProjectConsent, ProjectMember

# Notification keys owned by this module — registered so that the
# Communication preference router can mute them independently.
PROJECT_EVENT_KEYS = (
    "project.created", "project.updated", "project.submitted",
    "project.completed", "project.archived", "project.reopened",
    "project.cancelled", "project.visibility_lowered",
    "project.team.invited", "project.team.joined", "project.team.removed",
    "project.team.role_assigned", "project.team.join_requested",
    "project.team.join_decided", "project.milestone.created",
    "project.milestone.completed", "project.milestone.reviewed",
    "project.milestone.overdue", "project.task.assigned",
    "project.progress.posted", "project.documentation.reviewed",
    "project.submission.marked", "project.submission.locked",
    "project.resubmission", "project.evaluation.assigned",
    "project.evaluation.completed", "project.evaluation.appealed",
    "project.award.issued", "project.publication.requested",
    "project.publication.approved", "project.publication.rejected",
    "project.publication.unpublished", "project.sponsorship.accepted",
    "project.ai.summary",
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def team_ids(db: Session, project: Project, *, include_supervisor: bool = True) -> list[str]:
    ids = [
        r[0] for r in db.query(ProjectMember.user_id).filter(
            ProjectMember.project_id == project.id,
            ProjectMember.status.in_(("active", "invited")),
        ).all()
    ]
    if include_supervisor and project.supervisor_id and project.supervisor_id not in ids:
        ids.append(project.supervisor_id)
    return ids


def owner_and_supervisor(project: Project) -> list[str]:
    ids = [project.owner_id]
    if project.supervisor_id and project.supervisor_id != project.owner_id:
        ids.append(project.supervisor_id)
    return ids


def emit(
    db: Session,
    *,
    project: Project | None,
    event_key: str,
    subject: str,
    recipients: list[str],
    body: str | None = None,
    sms_body: str | None = None,
    link_url: str | None = None,
    force_send: bool = False,
    source_id: str | None = None,
    payload: dict | None = None,
) -> None:
    """Fan out one notification to many recipients."""
    from app.services.notification_service import notify_user

    for user_id in {r for r in recipients if r}:
        try:
            notify_user(
                db,
                user_id=user_id,
                subject=subject,
                html_body=body,
                text_body=body,
                sms_body=sms_body,
                event_key=event_key,
                force_send=force_send,
                source_type="project",
                source_id=source_id or (project.id if project else None),
                link_url=link_url,
                payload=payload,
            )
        except Exception:  # pragma: no cover — delivery must never break the action
            continue


def log_project_event(
    db: Session,
    *,
    project: Project,
    action: str,
    actor_id: str | None,
    reason: str | None = None,
    old_value: str | None = None,
    new_value: str | None = None,
    detail: dict | None = None,
) -> None:
    """Immutable audit trail for project actions (Q3)."""
    from app.services.admin_audit_service import log_admin_action

    log_admin_action(
        db,
        actor_id=actor_id,
        action=action,
        target_type="project",
        target_id=project.id,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
    )
    if detail:
        _record_detail(db, project=project, action=action, detail=detail)


def _record_detail(db: Session, *, project: Project, action: str, detail: dict) -> None:
    """Structured detail is appended to the project's audit-visible progress log."""
    from app.models.project import ProjectProgressUpdate

    db.add(ProjectProgressUpdate(
        project_id=project.id,
        author_id=project.owner_id,
        content=f"[audit] {action}",
        evidence=[detail],
    ))
    db.commit()


def scoped_event_key(base: str, scope: str | None) -> str:
    return f"{base}.{scope}" if scope else base


# ============================================================================
# Q4 — Consent service
# ============================================================================

def record_consent(
    db: Session,
    *,
    object_type: str,
    object_id: str,
    user_id: str,
    party_role: str,
    consent_type: str,
    scope: str | None = None,
    status: str = "granted",
) -> ProjectConsent:
    existing = (
        db.query(ProjectConsent)
        .filter(
            ProjectConsent.object_type == object_type,
            ProjectConsent.object_id == object_id,
            ProjectConsent.user_id == user_id,
            ProjectConsent.consent_type == consent_type,
        )
        .first()
    )
    if existing:
        existing.status = status
        existing.scope = scope
        if status == "withdrawn":
            existing.withdrawn_at = _now()
        else:
            existing.withdrawn_at = None
        db.commit()
        db.refresh(existing)
        return existing

    row = ProjectConsent(
        object_type=object_type,
        object_id=object_id,
        user_id=user_id,
        party_role=party_role,
        consent_type=consent_type,
        scope=scope,
        status=status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def withdraw_consent(
    db: Session, *, object_type: str, object_id: str, user_id: str,
    consent_type: str, reason: str | None = None,
) -> ProjectConsent:
    row = (
        db.query(ProjectConsent)
        .filter(
            ProjectConsent.object_type == object_type,
            ProjectConsent.object_id == object_id,
            ProjectConsent.user_id == user_id,
            ProjectConsent.consent_type == consent_type,
        )
        .first()
    )
    if not row:
        row = record_consent(
            db, object_type=object_type, object_id=object_id, user_id=user_id,
            party_role="unknown", consent_type=consent_type,
        )
    row.status = "withdrawn"
    row.withdrawn_at = _now()
    row.withdrawn_reason = reason
    db.commit()
    db.refresh(row)
    return row


def consent_status(
    db: Session, *, object_type: str, object_id: str, consent_type: str,
) -> dict:
    rows = (
        db.query(ProjectConsent)
        .filter(
            ProjectConsent.object_type == object_type,
            ProjectConsent.object_id == object_id,
            ProjectConsent.consent_type == consent_type,
        )
        .all()
    )
    granted = [r.user_id for r in rows if r.status == "granted"]
    withdrawn = [r.user_id for r in rows if r.status == "withdrawn"]
    return {
        "granted": granted,
        "withdrawn": withdrawn,
        "all_granted": bool(rows) and not withdrawn,
        "records": rows,
    }
