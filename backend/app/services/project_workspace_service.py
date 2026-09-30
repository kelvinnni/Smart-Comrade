"""
Module 006 — project workspace (Group C), milestones (Group D) and
documentation (Group E).

Discussions, files and announcements live in the Projects module so the
module owns its own retention and access rules; tasks, milestones,
documentation, submissions and evaluations are native here too.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.project import (
    MILESTONE_STATUSES, Project, ProjectAnnouncement, ProjectDiscussion,
    ProjectDocumentation, ProjectDocumentationVersion, ProjectFile,
    ProjectMilestone, ProjectProgressUpdate, ProjectTask,
)
from app.services import project_notification_service as pnotify
from app.services import project_service as project_svc
from app.services.project_service import ProjectError


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _require(db: Session, project_id: str) -> Project:
    return project_svc._require(db, project_id)


def _assert_member(db: Session, project: Project, user_id: str) -> None:
    if (project_svc.member_of(db, project.id, user_id)
            or project_svc.is_owner(project, user_id)
            or project_svc.is_supervisor(project, user_id)
            or project_svc.is_platform_admin(db, user_id)):
        return
    raise ProjectError("Only project members may do this.", 403)


def _touch(db: Session, project: Project) -> None:
    project.last_activity_at = _now()
    db.commit()


# ============================================================================
# C1 — Discussions
# ============================================================================

def post_discussion(
    db: Session, *, project_id: str, author_id: str, topic: str, content: str,
    parent_id: str | None = None,
) -> ProjectDiscussion:
    project = _require(db, project_id)
    _assert_member(db, project, author_id)

    row = ProjectDiscussion(
        project_id=project_id, author_id=author_id, topic=topic,
        content=content, parent_id=parent_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    _touch(db, project)

    if not parent_id:
        pnotify.emit(
            db, project=project, event_key="project.discussion.posted",
            subject=f"New discussion in {project.title}: {topic}",
            recipients=[r for r in pnotify.team_ids(db, project) if r != author_id],
            body=content[:280],
            link_url=f"/projects/{project.id}/discussions",
        )
    return row


def list_discussions(db: Session, *, project_id: str, viewer_id: str) -> list[ProjectDiscussion]:
    project = _require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    return (
        db.query(ProjectDiscussion)
        .filter(ProjectDiscussion.project_id == project_id)
        .order_by(ProjectDiscussion.created_at.desc())
        .all()
    )


# ============================================================================
# C2 — Files
# ============================================================================

def add_file(
    db: Session, *, project_id: str, uploader_id: str, original_name: str,
    stored_path: str | None = None, content_type: str | None = None,
    size_bytes: int | None = None, description: str | None = None,
    parent_version_id: str | None = None,
) -> ProjectFile:
    project = _require(db, project_id)
    _assert_member(db, project, uploader_id)

    row = ProjectFile(
        project_id=project_id, uploader_id=uploader_id,
        original_name=original_name, stored_path=stored_path,
        content_type=content_type, size_bytes=size_bytes,
        description=description, parent_version_id=parent_version_id,
        scan_status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    _touch(db, project)
    return row


def record_scan_result(
    db: Session, *, file_id: str, status: str,
) -> ProjectFile:
    if status not in ("pending", "scanning", "clean", "infected", "failed", "skipped"):
        raise ProjectError(f"Unknown scan status '{status}'.", 400)
    row = db.query(ProjectFile).filter(ProjectFile.id == file_id).first()
    if not row:
        raise ProjectError("File not found.", 404)
    row.scan_status = status
    db.commit()
    db.refresh(row)
    if status == "infected":
        project = _require(db, row.project_id)
        pnotify.emit(
            db, project=project, event_key="project.file.infected",
            subject="A shared file failed the malware scan",
            recipients=pnotify.team_ids(db, project),
            body=f"\"{row.original_name}\" was quarantined.",
            force_send=True,
        )
    return row


def list_files(db: Session, *, project_id: str, viewer_id: str) -> list[ProjectFile]:
    project = _require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    return (
        db.query(ProjectFile)
        .filter(ProjectFile.project_id == project_id)
        .order_by(ProjectFile.created_at.desc())
        .all()
    )


# ============================================================================
# C3 — Tasks
# ============================================================================

def create_task(
    db: Session, *, project_id: str, actor_id: str, title: str,
    description: str | None = None, assignee_id: str | None = None,
    due_date: datetime | None = None, priority: str = "medium",
) -> ProjectTask:
    project = _require(db, project_id)
    _assert_member(db, project, actor_id)
    if priority not in ("low", "medium", "high", "urgent"):
        raise ProjectError("Invalid priority.", 400)
    if assignee_id and not project_svc.member_of(db, project_id, assignee_id):
        raise ProjectError("Assignee is not an active team member.", 400)

    row = ProjectTask(
        project_id=project_id, title=title, description=description,
        assignee_id=assignee_id, created_by=actor_id, due_date=due_date,
        priority=priority, status="todo",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    _touch(db, project)

    if assignee_id and assignee_id != actor_id:
        pnotify.emit(
            db, project=project, event_key="project.task.assigned",
            subject=f"New task in {project.title}",
            recipients=[assignee_id],
            body=title,
            link_url=f"/projects/{project.id}/tasks",
        )
    return row


def update_task(
    db: Session, *, task_id: str, actor_id: str, changes: dict,
) -> ProjectTask:
    row = db.query(ProjectTask).filter(ProjectTask.id == task_id).first()
    if not row:
        raise ProjectError("Task not found.", 404)
    project = _require(db, row.project_id)
    _assert_member(db, project, actor_id)

    for field in ("title", "description", "due_date", "priority"):
        if field in changes and changes[field] is not None:
            setattr(row, field, changes[field])
    if "assignee_id" in changes and changes["assignee_id"] is not None:
        if not project_svc.member_of(db, project.id, changes["assignee_id"]):
            raise ProjectError("Assignee is not an active team member.", 400)
        row.assignee_id = changes["assignee_id"]
    if "status" in changes and changes["status"]:
        if changes["status"] not in ("todo", "in_progress", "completed", "postponed", "cancelled"):
            raise ProjectError("Invalid task status.", 400)
        row.status = changes["status"]
        row.completed_at = _now() if changes["status"] == "completed" else None
    db.commit()
    db.refresh(row)
    _touch(db, project)
    return row


def list_tasks(
    db: Session, *, project_id: str, viewer_id: str, status: str | None = None,
    assignee_id: str | None = None,
) -> list[ProjectTask]:
    project = _require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    q = db.query(ProjectTask).filter(ProjectTask.project_id == project_id)
    if status:
        q = q.filter(ProjectTask.status == status)
    if assignee_id:
        q = q.filter(ProjectTask.assignee_id == assignee_id)
    return q.order_by(ProjectTask.created_at.desc()).all()


# ============================================================================
# C4 — Announcements
# ============================================================================

def post_announcement(
    db: Session, *, project_id: str, actor_id: str, title: str, content: str,
    priority: str = "normal",
) -> ProjectAnnouncement:
    project = _require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    row = ProjectAnnouncement(
        project_id=project_id, author_id=actor_id, title=title,
        content=content, priority=priority,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.announcement",
        subject=f"[{project.title}] {title}",
        recipients=[r for r in pnotify.team_ids(db, project) if r != actor_id],
        body=content,
        link_url=f"/projects/{project.id}/announcements",
    )
    return row


# ============================================================================
# C5 — Progress updates
# ============================================================================

def post_progress(
    db: Session, *, project_id: str, author_id: str, content: str,
    evidence: list | None = None, milestone_id: str | None = None,
) -> ProjectProgressUpdate:
    project = _require(db, project_id)
    _assert_member(db, project, author_id)

    row = ProjectProgressUpdate(
        project_id=project_id, author_id=author_id, content=content,
        evidence=evidence or [], milestone_id=milestone_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    _touch(db, project)

    pnotify.emit(
        db, project=project, event_key="project.progress.posted",
        subject=f"Progress update on {project.title}",
        recipients=pnotify.owner_and_supervisor(project),
        body=content[:280],
        link_url=f"/projects/{project.id}/progress",
    )
    return row


def progress_timeline(db: Session, *, project_id: str, viewer_id: str) -> list[dict]:
    project = _require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    rows = (
        db.query(ProjectProgressUpdate)
        .filter(ProjectProgressUpdate.project_id == project_id)
        .order_by(ProjectProgressUpdate.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id, "author_id": r.author_id, "content": r.content,
            "evidence": r.evidence, "milestone_id": r.milestone_id,
            "created_at": r.created_at,
        }
        for r in rows
    ]


# ============================================================================
# D1 — Milestone creation
# ============================================================================

def create_milestone(
    db: Session, *, project_id: str, actor_id: str, title: str,
    description: str | None = None, responsible_member_ids: list | None = None,
    expected_deliverables: str | None = None, deadline: datetime | None = None,
) -> ProjectMilestone:
    project = _require(db, project_id)
    _assert_member(db, project, actor_id)

    for member_id in responsible_member_ids or []:
        if not project_svc.member_of(db, project_id, member_id):
            raise ProjectError(f"{member_id} is not an active team member.", 400)

    row = ProjectMilestone(
        project_id=project_id, title=title, description=description,
        responsible_member_ids=responsible_member_ids or [],
        expected_deliverables=expected_deliverables, deadline=deadline,
        status="created",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.milestone.created",
        subject=f"Milestone added to {project.title}",
        recipients=responsible_member_ids or [],
        body=title,
        link_url=f"/projects/{project.id}/milestones",
    )
    return row


def complete_milestone(
    db: Session, *, milestone_id: str, actor_id: str,
    evidence: dict | None = None,
) -> ProjectMilestone:
    row = db.query(ProjectMilestone).filter(ProjectMilestone.id == milestone_id).first()
    if not row:
        raise ProjectError("Milestone not found.", 404)
    project = _require(db, row.project_id)
    _assert_member(db, project, actor_id)
    if row.status == "reviewed":
        raise ProjectError("This milestone has already been reviewed.", 409)

    row.status = "completed"
    row.completion_evidence = evidence
    row.completed_at = _now()
    db.commit()
    db.refresh(row)

    if project.supervisor_id:
        pnotify.emit(
            db, project=project, event_key="project.milestone.completed",
            subject=f"Milestone completed in {project.title}",
            recipients=[project.supervisor_id],
            body=row.title,
            link_url=f"/projects/{project.id}/milestones",
        )
    return row


def review_milestone(
    db: Session, *, milestone_id: str, actor_id: str, accepted: bool,
    notes: str | None = None,
) -> ProjectMilestone:
    row = db.query(ProjectMilestone).filter(ProjectMilestone.id == milestone_id).first()
    if not row:
        raise ProjectError("Milestone not found.", 404)
    project = _require(db, row.project_id)
    if not (project_svc.is_supervisor(project, actor_id)
            or project_svc.is_platform_admin(db, actor_id)
            or project_svc.is_institution_admin(db, actor_id)):
        raise ProjectError("Only a supervisor or evaluator may review milestones.", 403)
    if row.status != "completed":
        raise ProjectError("Only completed milestones can be reviewed.", 409)

    row.status = "reviewed" if accepted else "in_progress"
    row.reviewed_by = actor_id
    row.review_notes = notes
    row.reviewed_at = _now()
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.milestone.reviewed",
        subject=f"Milestone {'accepted' if accepted else 'returned'} in {project.title}",
        recipients=pnotify.team_ids(db, project),
        body=notes or row.title,
    )
    return row


def milestone_timeline(db: Session, *, project_id: str, viewer_id: str) -> dict:
    project = _require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    rows = (
        db.query(ProjectMilestone)
        .filter(ProjectMilestone.project_id == project_id)
        .order_by(ProjectMilestone.deadline.asc().nullslast(), ProjectMilestone.created_at.asc())
        .all()
    )
    now = _now()
    overdue = [
        {"id": r.id, "title": r.title, "deadline": r.deadline}
        for r in rows
        if r.deadline and r.deadline < now and r.status not in ("completed", "reviewed")
    ]
    upcoming = [
        {"id": r.id, "title": r.title, "deadline": r.deadline}
        for r in rows
        if r.deadline and r.deadline >= now and r.status not in ("completed", "reviewed")
    ]
    return {
        "milestones": [
            {
                "id": r.id, "title": r.title, "status": r.status,
                "deadline": r.deadline, "responsible_member_ids": r.responsible_member_ids,
            }
            for r in rows
        ],
        "overdue": overdue,
        "upcoming": upcoming,
    }


def flag_overdue_milestones(db: Session, *, project_id: str) -> int:
    now = _now()
    rows = (
        db.query(ProjectMilestone)
        .filter(
            ProjectMilestone.project_id == project_id,
            ProjectMilestone.deadline < now,
            ProjectMilestone.status.in_(("created", "in_progress")),
        )
        .all()
    )
    for row in rows:
        row.status = "in_progress"
    if rows:
        db.commit()
    return len(rows)


# ============================================================================
# E1 / E4 — Documentation
# ============================================================================

STRUCTURED_SECTIONS = (
    "proposal", "objectives", "requirements", "design", "methodology",
    "testing", "results", "conclusions", "recommendations",
)
TECHNICAL_SECTIONS = (
    "architecture", "database_design", "api_documentation",
    "installation_instructions", "user_documentation",
)


def upsert_documentation(
    db: Session, *, project_id: str, author_id: str, doc_kind: str,
    section: str, content: str, title: str | None = None,
) -> ProjectDocumentation:
    project = _require(db, project_id)
    _assert_member(db, project, author_id)

    if doc_kind == "structured" and section not in STRUCTURED_SECTIONS:
        raise ProjectError(f"Unknown structured section '{section}'.", 400)
    if doc_kind == "technical" and section not in TECHNICAL_SECTIONS:
        raise ProjectError(f"Unknown technical section '{section}'.", 400)

    row = (
        db.query(ProjectDocumentation)
        .filter(
            ProjectDocumentation.project_id == project_id,
            ProjectDocumentation.doc_kind == doc_kind,
            ProjectDocumentation.section == section,
        )
        .first()
    )
    if row:
        db.add(ProjectDocumentationVersion(
            documentation_id=row.id, version=row.version,
            content=row.content, author_id=row.author_id,
        ))
        row.version += 1
        row.content = content
        row.author_id = author_id
        row.title = title or row.title
        row.status = "draft"
    else:
        row = ProjectDocumentation(
            project_id=project_id, author_id=author_id, doc_kind=doc_kind,
            section=section, title=title, content=content, version=1,
            status="draft",
        )
        db.add(row)
    db.commit()
    db.refresh(row)
    _touch(db, project)
    return row


def documentation_versions(db: Session, *, documentation_id: str) -> list[ProjectDocumentationVersion]:
    return (
        db.query(ProjectDocumentationVersion)
        .filter(ProjectDocumentationVersion.documentation_id == documentation_id)
        .order_by(ProjectDocumentationVersion.version.desc())
        .all()
    )


def review_documentation(
    db: Session, *, documentation_id: str, actor_id: str, accepted: bool,
    notes: str | None = None,
) -> ProjectDocumentation:
    row = db.query(ProjectDocumentation).filter(ProjectDocumentation.id == documentation_id).first()
    if not row:
        raise ProjectError("Documentation not found.", 404)
    project = _require(db, row.project_id)
    if not (project_svc.is_supervisor(project, actor_id)
            or project_svc.is_platform_admin(db, actor_id)):
        raise ProjectError("Only a supervisor or evaluator may review documentation.", 403)

    row.status = "accepted" if accepted else "changes_requested"
    row.review_notes = notes
    row.reviewed_by = actor_id
    row.reviewed_at = _now()
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.documentation.reviewed",
        subject=f"Documentation {'accepted' if accepted else 'returned'} in {project.title}",
        recipients=pnotify.team_ids(db, project),
        body=notes or row.section,
    )
    return row


def list_documentation(db: Session, *, project_id: str, viewer_id: str) -> list[ProjectDocumentation]:
    project = _require(db, project_id)
    project_svc.assert_can_view(db, project, viewer_id)
    return (
        db.query(ProjectDocumentation)
        .filter(ProjectDocumentation.project_id == project_id)
        .order_by(ProjectDocumentation.doc_kind, ProjectDocumentation.section)
        .all()
    )
