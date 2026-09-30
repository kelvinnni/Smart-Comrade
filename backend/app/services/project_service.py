"""
Module 006 — Projects & Innovation : project lifecycle + discovery.

Group A services (project creation, update, visibility, completion,
archive, reopening) plus the ten-dimension discovery query used by the
institution/school/course/unit/semester boards.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.academic import Unit, Course, School, Institution
from app.models.group import GroupMembership
from app.models.project import (
    PROJECT_TYPES, PROJECT_VISIBILITIES, Project, ProjectMember,
    RECRUITMENT_MODES,
)
from app.models.user import User
from app.services import access_gate_service as gate
from app.services import project_notification_service as pnotify
from app.services.role_service import resolve_user_permissions


class ProjectError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


INACTIVITY_ARCHIVE_DAYS = 120


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Access helpers
# ============================================================================

def is_platform_admin(db: Session, user_id: str) -> bool:
    roles, _ = resolve_user_permissions(db, user_id)
    return bool({"super_admin", "platform_admin"} & set(roles or []))


def is_institution_admin(db: Session, user_id: str) -> bool:
    roles, _ = resolve_user_permissions(db, user_id)
    return bool({"institution_admin", "county_admin", "regional_admin"} & set(roles or []))


def member_of(db: Session, project_id: str, user_id: str) -> ProjectMember | None:
    return (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
            ProjectMember.status == "active",
        )
        .first()
    )


def member_roles(db: Session, project_id: str, user_id: str) -> list[str]:
    row = member_of(db, project_id, user_id)
    return list(row.roles or []) if row else []


def is_owner(project: Project, user_id: str) -> bool:
    return project.owner_id == user_id


def is_supervisor(project: Project, user_id: str) -> bool:
    return project.supervisor_id == user_id


def student_group_ids(db: Session, user_id: str) -> list[str]:
    return [
        r[0] for r in db.query(GroupMembership.group_id).filter(
            GroupMembership.user_id == user_id,
            GroupMembership.status == "active",
        ).all()
    ]


def assert_can_view(db: Session, project: Project, user_id: str) -> None:
    """Visibility enforcement. Private projects are owner + members only."""
    if is_owner(project, user_id) or is_supervisor(project, user_id):
        return
    if member_of(db, project.id, user_id):
        return
    if is_platform_admin(db, user_id):
        return

    vis = project.visibility
    if vis == "public":
        return

    viewer = db.query(User).filter(User.id == user_id).first()
    if vis == "group":
        if project.group_id and project.group_id in student_group_ids(db, user_id):
            return
        # Members of the owner's groups may see group-visible projects.
        owner_groups = set(student_group_ids(db, project.owner_id))
        if owner_groups & set(student_group_ids(db, user_id)):
            return
        raise ProjectError("This project is visible to its groups only.", 403)

    if vis == "institution":
        if viewer and project.institution_id and viewer.institution_id == project.institution_id:
            return
        raise ProjectError("This project is visible within its institution only.", 403)

    if vis == "cross_institution":
        # Cross-institution visibility is modelled as: any authenticated
        # student. Partner-institution allowlists are a V2 concern.
        if viewer and getattr(viewer, "user_type", None) in ("student", "solo_learner"):
            return
        raise ProjectError("This project is visible to students only.", 403)

    raise ProjectError("You do not have access to this project.", 403)


def assert_can_manage(db: Session, project: Project, user_id: str) -> None:
    if is_owner(project, user_id) or is_supervisor(project, user_id):
        return
    if "leader" in member_roles(db, project.id, user_id):
        return
    if is_platform_admin(db, user_id):
        return
    if is_institution_admin(db, user_id) and project.institution_id:
        viewer = db.query(User).filter(User.id == user_id).first()
        if viewer and viewer.institution_id == project.institution_id:
            return
    raise ProjectError("Only the owner, a project leader or a supervisor may do this.", 403)


# ============================================================================
# A1 — Project creation
# ============================================================================

def create_project(
    db: Session,
    *,
    owner: User,
    title: str,
    description: str | None = None,
    project_type: str,
    visibility: str = "private",
    unit_id: str | None = None,
    semester_id: str | None = None,
    group_id: str | None = None,
    category: str | None = None,
    tags: list | None = None,
    domain: str | None = None,
    origin: str = "student_initiated",
    recruitment_modes: list | None = None,
    skill_needs: list | None = None,
    linked_problem_id: str | None = None,
    assessment_id: str | None = None,
    supervisor_id: str | None = None,
) -> Project:
    if project_type not in PROJECT_TYPES:
        raise ProjectError(f"Unknown project type '{project_type}'.", 400)
    if visibility not in PROJECT_VISIBILITIES:
        raise ProjectError(f"Unknown visibility '{visibility}'.", 400)
    for mode in recruitment_modes or []:
        if mode not in RECRUITMENT_MODES:
            raise ProjectError(f"Unknown recruitment mode '{mode}'.", 400)

    gate.ensure_can_write(db, owner.id, surface="projects")
    _assert_project_limit(db, owner)

    institution_id = getattr(owner, "institution_id", None)
    school_id = course_id = None
    if unit_id:
        unit = db.query(Unit).filter(Unit.id == unit_id).first()
        if not unit:
            raise ProjectError("Unit not found.", 404)
        course = db.query(Course).filter(Course.id == unit.course_id).first()
        if course:
            course_id = course.id
            school = db.query(School).filter(School.id == course.school_id).first()
            if school:
                school_id = school.id
                institution_id = institution_id or school.institution_id
        semester_id = semester_id or getattr(unit, "semester_id", None)

    project = Project(
        owner_id=owner.id,
        institution_id=institution_id,
        school_id=school_id,
        course_id=course_id,
        unit_id=unit_id,
        semester_id=semester_id,
        group_id=group_id,
        title=title,
        description=description,
        project_type=project_type,
        category=category,
        status="proposed",
        visibility=visibility,
        origin=origin,
        team_status="forming",
        domain=domain,
        recruitment_modes=recruitment_modes or [],
        skill_needs=skill_needs or [],
        tags=tags or [],
        supervisor_id=supervisor_id,
        linked_problem_id=linked_problem_id,
        assessment_id=assessment_id,
        last_activity_at=_now(),
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    db.add(ProjectMember(
        project_id=project.id,
        user_id=owner.id,
        roles=["leader"],
        status="active",
        joined_at=_now(),
    ))
    db.commit()

    pnotify.emit(
        db, project=project, event_key="project.created",
        subject=f"Project created: {project.title}",
        recipients=[owner.id],
        body=f"Your project \"{project.title}\" is ready. Start building the team.",
        link_url=f"/projects/{project.id}",
    )
    return project


def _assert_project_limit(db: Session, owner: User) -> None:
    active = (
        db.query(Project)
        .filter(
            Project.owner_id == owner.id,
            Project.status.in_(("proposed", "active", "submitted")),
        )
        .count()
    )
    if active >= 25:
        raise ProjectError(
            "You have too many active projects. Complete or archive some first.", 409)


# ============================================================================
# A2 — Project update
# ============================================================================

UPDATABLE_FIELDS = ("title", "description", "visibility", "tags", "category",
                    "domain", "skill_needs", "recruitment_modes")


def update_project(
    db: Session, *, project_id: str, actor_id: str, changes: dict,
    reason: str | None = None,
) -> Project:
    project = _require(db, project_id)
    assert_can_manage(db, project, actor_id)
    if project.status == "archived":
        raise ProjectError("Archived projects are read-only. Reopen it first.", 409)

    applied = {}
    for field, value in changes.items():
        if value is None:
            continue
        if field not in UPDATABLE_FIELDS:
            raise ProjectError(f"Field '{field}' cannot be updated.", 400)
        if field == "visibility" and value not in PROJECT_VISIBILITIES:
            raise ProjectError(f"Unknown visibility '{value}'.", 400)
        old = getattr(project, field)
        if old != value:
            setattr(project, field, value)
            applied[field] = {"old": old, "new": value}

    project.last_activity_at = _now()
    db.commit()
    db.refresh(project)

    if applied:
        pnotify.log_project_event(
            db, project=project, action="project.updated", actor_id=actor_id,
            reason=reason, detail={"changes": applied},
        )
        if "visibility" in applied:
            _notify_viewers_on_lower(db, project, applied["visibility"])
    return project


def change_visibility(
    db: Session, *, project_id: str, actor_id: str, visibility: str,
    reason: str | None = None,
) -> Project:
    if visibility not in PROJECT_VISIBILITIES:
        raise ProjectError(f"Unknown visibility '{visibility}'.", 400)
    return update_project(
        db, project_id=project_id, actor_id=actor_id,
        changes={"visibility": visibility}, reason=reason,
    )


def _notify_viewers_on_lower(db: Session, project: Project, change: dict) -> None:
    order = {v: i for i, v in enumerate(PROJECT_VISIBILITIES)}
    old, new = change.get("old"), change.get("new")
    if old not in order or new not in order or order[new] >= order[old]:
        return
    pnotify.emit(
        db, project=project, event_key="project.visibility_lowered",
        subject=f"Visibility lowered for {project.title}",
        recipients=pnotify.team_ids(db, project),
        body=f"\"{project.title}\" is now visible to fewer people.",
        link_url=f"/projects/{project.id}",
    )


# ============================================================================
# Lifecycle transitions
# ============================================================================

def _require(db: Session, project_id: str) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise ProjectError("Project not found.", 404)
    return project


def mark_active(db: Session, *, project_id: str, actor_id: str) -> Project:
    project = _require(db, project_id)
    assert_can_manage(db, project, actor_id)
    if project.status not in ("proposed", "completed", "archived"):
        raise ProjectError(f"Cannot activate a project in status '{project.status}'.", 409)
    project.status = "active"
    project.team_status = "open" if project.team_status in ("forming", "dissolved") else project.team_status
    project.last_activity_at = _now()
    db.commit()
    db.refresh(project)
    pnotify.log_project_event(
        db, project=project, action="project.activated", actor_id=actor_id)
    return project


def submit_project(
    db: Session, *, project_id: str, actor_id: str, submission_id: str | None = None,
) -> Project:
    project = _require(db, project_id)
    assert_can_manage(db, project, actor_id)
    if project.status != "active":
        raise ProjectError("Only active projects can be submitted.", 409)
    project.status = "submitted"
    project.last_activity_at = _now()
    db.commit()
    db.refresh(project)
    pnotify.emit(
        db, project=project, event_key="project.submitted",
        subject=f"{project.title} submitted for evaluation",
        recipients=pnotify.team_ids(db, project),
        body="Your project has been marked for evaluation.",
        link_url=f"/projects/{project.id}",
        source_id=submission_id,
    )
    if is_supervisor(project, actor_id) is False and project.supervisor_id:
        pnotify.emit(
            db, project=project, event_key="project.submitted.supervisor",
            subject=f"{project.title} awaiting your evaluation",
            recipients=[project.supervisor_id],
            body="A project you supervise has been submitted.",
        )
    return project


def complete_project(
    db: Session, *, project_id: str, actor_id: str, confirm: bool = True,
) -> Project:
    project = _require(db, project_id)
    assert_can_manage(db, project, actor_id)
    if project.status not in ("submitted", "active"):
        raise ProjectError("Only submitted or active projects can be completed.", 409)

    from app.models.project import ProjectEvaluation, ProjectMilestone

    incomplete = (
        db.query(ProjectMilestone)
        .filter(
            ProjectMilestone.project_id == project_id,
            ProjectMilestone.status != "reviewed",
        )
        .count()
    )
    if incomplete and project.supervisor_id:
        raise ProjectError(
            f"{incomplete} milestone(s) are not yet reviewed.", 409)

    evals = (
        db.query(ProjectEvaluation)
        .filter(
            ProjectEvaluation.project_id == project_id,
            ProjectEvaluation.status == "completed",
        )
        .count()
    )
    if not evals and not confirm:
        raise ProjectError("No evaluation has been recorded yet.", 409)

    project.status = "completed"
    project.portfolio_eligible = True
    project.completion_confirmed_at = _now()
    project.last_activity_at = _now()
    db.commit()
    db.refresh(project)

    pnotify.emit(
        db, project=project, event_key="project.completed",
        subject=f"{project.title} completed",
        recipients=pnotify.team_ids(db, project),
        body="Congratulations — your project is complete and portfolio-eligible.",
        link_url=f"/projects/{project.id}",
    )
    return project


def archive_project(
    db: Session, *, project_id: str, actor_id: str, reason: str | None = None,
) -> Project:
    project = _require(db, project_id)
    assert_can_manage(db, project, actor_id)
    if project.status == "archived":
        return project
    project.status = "archived"
    project.archived_reason = reason
    db.commit()
    db.refresh(project)
    pnotify.log_project_event(
        db, project=project, action="project.archived", actor_id=actor_id,
        reason=reason)
    return project


def reopen_project(
    db: Session, *, project_id: str, actor_id: str, reason: str,
) -> Project:
    if not reason or len(reason.strip()) < 5:
        raise ProjectError("A reopening reason is required.", 400)
    project = _require(db, project_id)
    assert_can_manage(db, project, actor_id)
    if project.status not in ("completed", "archived", "cancelled"):
        raise ProjectError("Only completed, archived or cancelled projects can be reopened.", 409)
    project.status = "active"
    project.archived_reason = None
    project.cancelled_reason = None
    project.last_activity_at = _now()
    db.commit()
    db.refresh(project)
    pnotify.emit(
        db, project=project, event_key="project.reopened",
        subject=f"{project.title} reopened",
        recipients=pnotify.team_ids(db, project),
        body=f"Reason: {reason}",
        link_url=f"/projects/{project.id}",
    )
    return project


def cancel_project(
    db: Session, *, project_id: str, actor_id: str, reason: str,
) -> Project:
    if not reason or len(reason.strip()) < 5:
        raise ProjectError("A cancellation reason is required.", 400)
    project = _require(db, project_id)
    assert_can_manage(db, project, actor_id)
    project.status = "cancelled"
    project.cancelled_reason = reason
    db.commit()
    db.refresh(project)
    pnotify.log_project_event(
        db, project=project, action="project.cancelled", actor_id=actor_id,
        reason=reason)
    return project


def auto_archive_stale_projects(db: Session, days: int = INACTIVITY_ARCHIVE_DAYS) -> int:
    """System archival of inactive projects (A6)."""
    cutoff = _now() - timedelta(days=days)
    stale = (
        db.query(Project)
        .filter(
            Project.status.in_(("completed", "cancelled")),
            or_(Project.last_activity_at.is_(None), Project.last_activity_at < cutoff),
        )
        .all()
    )
    for project in stale:
        project.status = "archived"
        project.archived_reason = f"Auto-archived after {days} days of inactivity."
    if stale:
        db.commit()
    return len(stale)


# ============================================================================
# Discovery — the ten dimensions
# ============================================================================

def discover(
    db: Session,
    *,
    viewer_id: str,
    institution_id: str | None = None,
    school_id: str | None = None,
    course_id: str | None = None,
    unit_id: str | None = None,
    semester_id: str | None = None,
    year_level: int | None = None,
    project_type: str | None = None,
    origin: str | None = None,
    team_status: str | None = None,
    skill_needs: str | None = None,
    domain: str | None = None,
    engagement_mode: str | None = None,
    recruitment_mode: str | None = None,
    supervision: str | None = None,
    visibility: str | None = None,
    status: str | None = None,
    tag: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Project]:
    """
    Discovery across all ten dimensions. Only projects the viewer is
    allowed to see are returned.
    """
    q = db.query(Project)

    if institution_id:
        q = q.filter(Project.institution_id == institution_id)
    if school_id:
        q = q.filter(Project.school_id == school_id)
    if course_id:
        q = q.filter(Project.course_id == course_id)
    if unit_id:
        q = q.filter(Project.unit_id == unit_id)
    if semester_id:
        q = q.filter(Project.semester_id == semester_id)
    if year_level is not None:
        q = q.filter(Project.year_level == year_level)
    if project_type:
        q = q.filter(Project.project_type == project_type)
    if origin:
        q = q.filter(Project.origin == origin)
    if team_status:
        q = q.filter(Project.team_status == team_status)
    if domain:
        q = q.filter(Project.domain == domain)
    if engagement_mode:
        q = q.filter(Project.engagement_mode == engagement_mode)
    if supervision:
        q = q.filter(Project.supervision == supervision)
    if status:
        q = q.filter(Project.status == status)
    else:
        q = q.filter(Project.status.notin_(("cancelled",)))
    if visibility:
        q = q.filter(Project.visibility == visibility)
    if search:
        like = f"%{search}%"
        q = q.filter(or_(
            Project.title.ilike(like),
            Project.description.ilike(like),
        ))

    rows = q.order_by(Project.last_activity_at.desc().nullslast(), Project.created_at.desc()) \
            .limit(limit + 20).offset(offset).all()

    # Skill-need and tag filters applied in Python (JSON columns)
    out: list[Project] = []
    for project in rows:
        if skill_needs and skill_needs not in (project.skill_needs or []):
            continue
        if tag and tag not in (project.tags or []):
            continue
        if recruitment_mode and recruitment_mode not in (project.recruitment_modes or []):
            continue
        try:
            assert_can_view(db, project, viewer_id)
        except ProjectError:
            continue
        out.append(project)
        if len(out) >= limit:
            break
    return out


def project_units(db: Session, project_id: str) -> dict:
    project = _require(db, project_id)
    unit = db.query(Unit).filter(Unit.id == project.unit_id).first() if project.unit_id else None
    course = db.query(Course).filter(Course.id == project.course_id).first() if project.course_id else None
    school = db.query(School).filter(School.id == project.school_id).first() if project.school_id else None
    institution = (
        db.query(Institution).filter(Institution.id == project.institution_id).first()
        if project.institution_id else None
    )
    return {
        "project": project,
        "unit": unit,
        "course": course,
        "school": school,
        "institution": institution,
    }
