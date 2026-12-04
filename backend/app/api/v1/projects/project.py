"""Module 006 — Projects & Innovation : API router."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas import project as s
from app.services import project_ai_service as ai_svc
from app.services import project_innovation_service as innov
from app.services import project_portfolio_service as portfolio
from app.services import project_service as svc
from app.services import project_showcase_service as showcase
from app.services import project_submission_service as sub_svc
from app.services import project_team_service as team
from app.services import project_workspace_service as ws
from app.services.project_service import ProjectError

router = APIRouter(tags=["Projects"])


def _err(e):
    raise HTTPException(getattr(e, "status_code", 400), getattr(e, "message", str(e)))


# ============================================================================
# Lifecycle
# ============================================================================

@router.post("/projects", status_code=201)
def create_project(
    payload: s.ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        project = svc.create_project(
            db, owner=current_user, title=payload.title,
            description=payload.description, project_type=payload.project_type,
            visibility=payload.visibility, unit_id=payload.unit_id,
            semester_id=payload.semester_id, group_id=payload.group_id,
            category=payload.category, tags=payload.tags, domain=payload.domain,
            origin=payload.origin, recruitment_modes=payload.recruitment_modes,
            skill_needs=payload.skill_needs,
            linked_problem_id=payload.linked_problem_id,
            assessment_id=payload.assessment_id,
            supervisor_id=payload.supervisor_id,
        )
    except ProjectError as e:
        _err(e)
    return {"id": project.id, "status": project.status, "title": project.title}


@router.get("/projects")
def discover_projects(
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
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = svc.discover(
        db, viewer_id=current_user.id, institution_id=institution_id,
        school_id=school_id, course_id=course_id, unit_id=unit_id,
        semester_id=semester_id, year_level=year_level, project_type=project_type,
        origin=origin, team_status=team_status, skill_needs=skill_needs,
        domain=domain, engagement_mode=engagement_mode,
        recruitment_mode=recruitment_mode, supervision=supervision,
        visibility=visibility, status=status, tag=tag, search=search,
        limit=limit, offset=offset,
    )
    return [
        {"id": p.id, "title": p.title, "project_type": p.project_type,
         "status": p.status, "visibility": p.visibility, "team_status": p.team_status,
         "owner_id": p.owner_id, "unit_id": p.unit_id, "domain": p.domain}
        for p in rows
    ]


@router.get("/projects/{project_id}")
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        project = svc._require(db, project_id)
        svc.assert_can_view(db, project, current_user.id)
        team_rows = team.list_members(db, project_id, status="active")
    except ProjectError as e:
        _err(e)
    return {
        "id": project.id, "title": project.title, "description": project.description,
        "project_type": project.project_type, "status": project.status,
        "visibility": project.visibility, "team_status": project.team_status,
        "origin": project.origin, "owner_id": project.owner_id,
        "supervisor_id": project.supervisor_id, "unit_id": project.unit_id,
        "tags": project.tags or [], "portfolio_eligible": project.portfolio_eligible,
        "members": [
            {"user_id": m.user_id, "roles": m.roles or [], "status": m.status}
            for m in team_rows
        ],
    }


@router.patch("/projects/{project_id}")
def update_project(
    project_id: str,
    payload: s.ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        project = svc.update_project(
            db, project_id=project_id, actor_id=current_user.id,
            changes=payload.model_dump(exclude_none=True), reason=payload.reason,
        )
    except ProjectError as e:
        _err(e)
    return {"id": project.id, "status": "updated"}


@router.post("/projects/{project_id}/visibility")
def change_visibility(
    project_id: str,
    payload: s.VisibilityChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        project = svc.change_visibility(
            db, project_id=project_id, actor_id=current_user.id,
            visibility=payload.visibility, reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": project.id, "visibility": project.visibility}


@router.post("/projects/{project_id}/activate")
def activate(project_id: str, current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    try:
        p = svc.mark_active(db, project_id=project_id, actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": p.id, "status": p.status}


@router.post("/projects/{project_id}/submit")
def submit(project_id: str, submission_id: str | None = None,
           current_user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    try:
        p = svc.submit_project(db, project_id=project_id,
                              actor_id=current_user.id, submission_id=submission_id)
    except ProjectError as e:
        _err(e)
    return {"id": p.id, "status": p.status}


@router.post("/projects/{project_id}/complete")
def complete(project_id: str, confirm: bool = True,
             current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    try:
        p = svc.complete_project(db, project_id=project_id,
                                actor_id=current_user.id, confirm=confirm)
    except ProjectError as e:
        _err(e)
    return {"id": p.id, "status": p.status, "portfolio_eligible": p.portfolio_eligible}


@router.post("/projects/{project_id}/archive")
def archive(project_id: str, payload: s.ReasonRequest,
            current_user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    try:
        p = svc.archive_project(db, project_id=project_id,
                                actor_id=current_user.id, reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": p.id, "status": p.status}


@router.post("/projects/{project_id}/reopen")
def reopen(project_id: str, payload: s.ReasonRequest,
           current_user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    try:
        p = svc.reopen_project(db, project_id=project_id,
                              actor_id=current_user.id, reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": p.id, "status": p.status}


@router.post("/projects/{project_id}/cancel")
def cancel(project_id: str, payload: s.ReasonRequest,
           current_user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    try:
        p = svc.cancel_project(db, project_id=project_id,
                              actor_id=current_user.id, reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": p.id, "status": p.status}


@router.post("/projects/system/auto-archive")
def auto_archive(current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    if not svc.is_platform_admin(db, current_user.id):
        raise HTTPException(403, "Platform admin only.")
    return {"archived": svc.auto_archive_stale_projects(db)}


@router.get("/projects/{project_id}/context")
def project_context(project_id: str, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        ctx = svc.project_units(db, project_id)
    except ProjectError as e:
        _err(e)
    return {
        "project_id": project_id,
        "unit": getattr(ctx["unit"], "name", None),
        "course": getattr(ctx["course"], "name", None),
        "school": getattr(ctx["school"], "name", None),
        "institution": getattr(ctx["institution"], "name", None),
    }


# ============================================================================
# Team
# ============================================================================

@router.get("/projects/{project_id}/members")
def list_members(project_id: str, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        svc.assert_can_view(db, svc._require(db, project_id), current_user.id)
    except ProjectError as e:
        _err(e)
    return [
        {"user_id": m.user_id, "roles": m.roles or [], "status": m.status,
         "joined_at": m.joined_at, "contribution_score": (
             float(m.contribution_score) if m.contribution_score is not None else None)}
        for m in team.list_members(db, project_id)
    ]


@router.post("/projects/{project_id}/invitations", status_code=201)
def invite_member(project_id: str, payload: s.InviteMember,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        inv = team.invite_member(
            db, project_id=project_id, actor_id=current_user.id,
            invitee_id=payload.invitee_id, proposed_role=payload.proposed_role,
            message=payload.message)
    except ProjectError as e:
        _err(e)
    return {"id": inv.id, "status": inv.status}


@router.post("/project-invitations/{invitation_id}/respond")
def respond_invitation(invitation_id: str, payload: s.InvitationResponse,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        return team.respond_invitation(
            db, invitation_id=invitation_id, invitee_id=current_user.id,
            accept=payload.accept, reason=payload.reason)
    except ProjectError as e:
        _err(e)


@router.post("/project-invitations/{invitation_id}/withdraw")
def withdraw_invitation(invitation_id: str,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        inv = team.withdraw_invitation(db, invitation_id=invitation_id,
                                       actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": inv.id, "status": inv.status}


@router.post("/projects/{project_id}/members", status_code=201)
def add_member(project_id: str, payload: s.AddMember,
               current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    try:
        m = team.add_member(db, project_id=project_id, actor_id=current_user.id,
                            user_id=payload.user_id, roles=payload.roles)
    except ProjectError as e:
        _err(e)
    return {"user_id": m.user_id, "roles": m.roles, "status": m.status}


@router.post("/projects/{project_id}/join-requests", status_code=201)
def request_join(project_id: str, payload: s.JoinRequestCreate,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = team.request_join(
            db, project_id=project_id, applicant_id=current_user.id,
            recruitment_mode=payload.recruitment_mode,
            motivation=payload.motivation, skills=payload.skills,
            requested_role=payload.requested_role)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/project-join-requests/{request_id}/decide")
def decide_join_request(request_id: str, payload: s.JoinDecision,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = team.decide_join_request(
            db, request_id=request_id, actor_id=current_user.id,
            accept=payload.accept, reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/projects/{project_id}/roles")
def assign_roles(project_id: str, payload: s.RoleAssignment,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        m = team.assign_roles(
            db, project_id=project_id, actor_id=current_user.id,
            user_id=payload.user_id, roles=payload.roles, replace=payload.replace)
    except ProjectError as e:
        _err(e)
    return {"user_id": m.user_id, "roles": m.roles}


@router.get("/projects/{project_id}/team-history")
def team_history(project_id: str, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        svc.assert_can_view(db, svc._require(db, project_id), current_user.id)
    except ProjectError as e:
        _err(e)
    return team.team_history(db, project_id)


@router.delete("/projects/{project_id}/members/{user_id}")
def remove_member(project_id: str, user_id: str, payload: s.ReasonRequest,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        m = team.remove_member(
            db, project_id=project_id, actor_id=current_user.id,
            user_id=user_id, reason=payload.reason,
            as_left=user_id == current_user.id)
    except ProjectError as e:
        _err(e)
    return {"user_id": m.user_id, "status": m.status}


@router.post("/projects/{project_id}/team-status")
def set_team_status(project_id: str, status: str = Query(...),
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        p = team.set_team_status(db, project_id=project_id,
                                 actor_id=current_user.id, status=status)
    except ProjectError as e:
        _err(e)
    return {"id": p.id, "team_status": p.team_status}


@router.post("/projects/{project_id}/peer-ratings", status_code=201)
def peer_rate(project_id: str, payload: s.PeerRating,
              current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    try:
        row = team.peer_rate(
            db, project_id=project_id, rater_id=current_user.id,
            ratee_id=payload.ratee_id, rating=payload.rating, comment=payload.comment)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "rating": float(row.rating) if row.rating is not None else None}


# ============================================================================
# Workspace
# ============================================================================

@router.post("/projects/{project_id}/discussions", status_code=201)
def post_discussion(project_id: str, payload: s.DiscussionCreate,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = ws.post_discussion(
            db, project_id=project_id, author_id=current_user.id,
            topic=payload.topic, content=payload.content, parent_id=payload.parent_id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "topic": row.topic}


@router.get("/projects/{project_id}/discussions")
def list_discussions(project_id: str, current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        rows = ws.list_discussions(db, project_id=project_id, viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return [
        {"id": r.id, "topic": r.topic, "content": r.content, "author_id": r.author_id,
         "parent_id": r.parent_id, "created_at": r.created_at}
        for r in rows
    ]


@router.post("/projects/{project_id}/files", status_code=201)
def add_file(project_id: str, payload: s.FileCreate,
             current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    try:
        row = ws.add_file(
            db, project_id=project_id, uploader_id=current_user.id,
            original_name=payload.original_name, stored_path=payload.stored_path,
            content_type=payload.content_type, size_bytes=payload.size_bytes,
            description=payload.description,
            parent_version_id=payload.parent_version_id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "scan_status": row.scan_status}


@router.get("/projects/{project_id}/files")
def list_files(project_id: str, current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    try:
        rows = ws.list_files(db, project_id=project_id, viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return [
        {"id": r.id, "name": r.original_name, "scan_status": r.scan_status,
         "size_bytes": r.size_bytes, "created_at": r.created_at}
        for r in rows
    ]


@router.post("/project-files/{file_id}/scan-result")
def record_scan(file_id: str, status: str = Query(...),
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = ws.record_scan_result(db, file_id=file_id, status=status)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "scan_status": row.scan_status}


@router.post("/projects/{project_id}/tasks", status_code=201)
def create_task(project_id: str, payload: s.TaskCreate,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = ws.create_task(
            db, project_id=project_id, actor_id=current_user.id, title=payload.title,
            description=payload.description, assignee_id=payload.assignee_id,
            due_date=payload.due_date, priority=payload.priority)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.patch("/project-tasks/{task_id}")
def update_task(task_id: str, payload: s.TaskUpdate,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = ws.update_task(db, task_id=task_id, actor_id=current_user.id,
                             changes=payload.model_dump(exclude_none=True))
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/projects/{project_id}/tasks")
def list_tasks(project_id: str, status: str | None = None,
               assignee_id: str | None = None,
               current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    try:
        rows = ws.list_tasks(db, project_id=project_id, viewer_id=current_user.id,
                             status=status, assignee_id=assignee_id)
    except ProjectError as e:
        _err(e)
    return [
        {"id": r.id, "title": r.title, "status": r.status, "priority": r.priority,
         "assignee_id": r.assignee_id, "due_date": r.due_date}
        for r in rows
    ]


@router.post("/projects/{project_id}/announcements", status_code=201)
def post_announcement(project_id: str, payload: s.AnnouncementCreate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = ws.post_announcement(
            db, project_id=project_id, actor_id=current_user.id,
            title=payload.title, content=payload.content, priority=payload.priority)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "title": row.title}


@router.post("/projects/{project_id}/progress", status_code=201)
def post_progress(project_id: str, payload: s.ProgressCreate,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = ws.post_progress(
            db, project_id=project_id, author_id=current_user.id,
            content=payload.content, evidence=payload.evidence,
            milestone_id=payload.milestone_id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id}


@router.get("/projects/{project_id}/progress")
def progress_timeline(project_id: str, current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        return ws.progress_timeline(db, project_id=project_id, viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)


# ============================================================================
# Milestones
# ============================================================================

@router.post("/projects/{project_id}/milestones", status_code=201)
def create_milestone(project_id: str, payload: s.MilestoneCreate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = ws.create_milestone(
            db, project_id=project_id, actor_id=current_user.id, title=payload.title,
            description=payload.description,
            responsible_member_ids=payload.responsible_member_ids,
            expected_deliverables=payload.expected_deliverables,
            deadline=payload.deadline)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/project-milestones/{milestone_id}/complete")
def complete_milestone(milestone_id: str, payload: s.MilestoneComplete,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = ws.complete_milestone(db, milestone_id=milestone_id,
                                    actor_id=current_user.id, evidence=payload.evidence)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/project-milestones/{milestone_id}/review")
def review_milestone(milestone_id: str, payload: s.MilestoneReview,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = ws.review_milestone(db, milestone_id=milestone_id,
                                  actor_id=current_user.id, accepted=payload.accepted,
                                  notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/projects/{project_id}/milestones")
def milestone_timeline(project_id: str, current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        return ws.milestone_timeline(db, project_id=project_id, viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)


# ============================================================================
# Documentation
# ============================================================================

@router.put("/projects/{project_id}/documentation")
def upsert_documentation(project_id: str, payload: s.DocumentationUpsert,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    try:
        row = ws.upsert_documentation(
            db, project_id=project_id, author_id=current_user.id,
            doc_kind=payload.doc_kind, section=payload.section,
            content=payload.content, title=payload.title)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "version": row.version, "status": row.status}


@router.get("/projects/{project_id}/documentation")
def list_documentation(project_id: str, current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        rows = ws.list_documentation(db, project_id=project_id, viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return [
        {"id": r.id, "doc_kind": r.doc_kind, "section": r.section, "version": r.version,
         "status": r.status, "content": r.content, "review_notes": r.review_notes}
        for r in rows
    ]


@router.get("/project-documentation/{documentation_id}/versions")
def documentation_versions(documentation_id: str,
                           current_user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    rows = ws.documentation_versions(db, documentation_id=documentation_id)
    return [
        {"id": r.id, "version": r.version, "content": r.content,
         "author_id": r.author_id, "created_at": r.created_at}
        for r in rows
    ]


@router.post("/project-documentation/{documentation_id}/review")
def review_documentation(documentation_id: str, payload: s.DocumentationReview,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    try:
        row = ws.review_documentation(
            db, documentation_id=documentation_id, actor_id=current_user.id,
            accepted=payload.accepted, notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


# ============================================================================
# Submissions + evaluation
# ============================================================================

@router.post("/projects/{project_id}/submissions", status_code=201)
def create_submission(project_id: str, payload: s.SubmissionCreate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = sub_svc.create_draft(
            db, project_id=project_id, author_id=current_user.id, files=payload.files,
            documentation_links=payload.documentation_links, notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "version": row.version, "status": row.status}


@router.patch("/project-submissions/{submission_id}")
def update_submission(submission_id: str, payload: s.SubmissionUpdate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = sub_svc.update_draft(
            db, submission_id=submission_id, actor_id=current_user.id,
            changes=payload.model_dump(exclude_none=True))
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/project-submissions/{submission_id}/mark")
def mark_submission(submission_id: str, payload: s.MarkSubmission,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = sub_svc.mark_submission(
            db, submission_id=submission_id, actor_id=current_user.id,
            reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/project-submissions/{submission_id}/lock")
def lock_submission(submission_id: str,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = sub_svc.lock_submission(db, submission_id=submission_id,
                                     actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/projects/{project_id}/resubmit", status_code=201)
def resubmit(project_id: str, payload: s.ResubmitRequest,
             current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    try:
        row = sub_svc.resubmit(
            db, project_id=project_id, actor_id=current_user.id, reason=payload.reason,
            files=payload.files, documentation_links=payload.documentation_links,
            notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "version": row.version, "status": row.status}


@router.get("/projects/{project_id}/submissions")
def submission_history(project_id: str, current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        return sub_svc.submission_history(db, project_id=project_id,
                                         viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)


@router.post("/projects/{project_id}/evaluators", status_code=201)
def assign_evaluator(project_id: str, payload: s.EvaluatorAssign,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = sub_svc.assign_evaluator(
            db, project_id=project_id, actor_id=current_user.id,
            evaluator_id=payload.evaluator_id, submission_id=payload.submission_id,
            rubric=payload.rubric)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "rubric": row.rubric}


@router.post("/project-evaluations/{evaluation_id}/submit")
def submit_evaluation(evaluation_id: str, payload: s.EvaluationSubmit,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = sub_svc.submit_evaluation(
            db, evaluation_id=evaluation_id, actor_id=current_user.id,
            criteria=payload.criteria, feedback=payload.feedback,
            decision=payload.decision)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status,
            "score": float(row.score) if row.score is not None else None,
            "max_score": float(row.max_score) if row.max_score is not None else None}


@router.post("/project-evaluations/{evaluation_id}/appeal")
def appeal_evaluation(evaluation_id: str, payload: s.EvaluationAppeal,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = sub_svc.appeal_evaluation(
            db, evaluation_id=evaluation_id, actor_id=current_user.id,
            reason=payload.reason, panel=payload.panel)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/project-evaluations/{evaluation_id}/appeal/decide")
def decide_appeal(evaluation_id: str, payload: s.AppealDecision,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = sub_svc.resolve_appeal(
            db, evaluation_id=evaluation_id, actor_id=current_user.id,
            outcome=payload.outcome, corrected_score=payload.corrected_score,
            notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/project-evaluations/{evaluation_id}/contributions", status_code=201)
def set_contribution(evaluation_id: str, payload: s.ContributionScore,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = team.set_contribution_score(
            db, evaluation_id=evaluation_id, actor_id=current_user.id,
            member_id=payload.member_id, score=payload.score,
            max_score=payload.max_score, justification=payload.justification,
            evidence=payload.evidence)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "member_id": row.member_id,
            "score": float(row.score) if row.score is not None else None}


@router.get("/projects/{project_id}/evaluations")
def evaluation_records(project_id: str, current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        return sub_svc.evaluation_records(db, project_id=project_id,
                                         viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)


# ============================================================================
# Portfolio
# ============================================================================

@router.post("/portfolio/items", status_code=201)
def add_portfolio_item(payload: s.PortfolioItemCreate,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = portfolio.add_item(
            db, user_id=current_user.id, project_id=payload.project_id,
            title=payload.title, summary=payload.summary,
            item_type=payload.item_type, artifact_refs=payload.artifact_refs,
            visibility=payload.visibility)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "visibility": row.visibility}


@router.get("/portfolio/items")
def list_portfolio_items(user_id: str | None = None,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    target = user_id or current_user.id
    rows = portfolio.list_items(db, user_id=target,
                                include_private=target == current_user.id)
    return [
        {"id": r.id, "title": r.title, "summary": r.summary, "visibility": r.visibility,
         "verified": r.verified, "project_id": r.project_id,
         "verification_code": r.verification_code}
        for r in rows
    ]


@router.post("/portfolio/items/{item_id}/visibility")
def set_portfolio_visibility(item_id: str, payload: s.PortfolioVisibility,
                             current_user: User = Depends(get_current_user),
                             db: Session = Depends(get_db)):
    try:
        row = portfolio.set_visibility(db, item_id=item_id, user_id=current_user.id,
                                      visibility=payload.visibility)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "visibility": row.visibility}


@router.post("/portfolio/items/{item_id}/share")
def share_portfolio_item(item_id: str, payload: s.PortfolioShare,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    try:
        row = portfolio.share_item(db, item_id=item_id, user_id=current_user.id,
                                   share_with=payload.share_with)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "shared_with": row.shared_with}


@router.post("/portfolio/items/{item_id}/unshare")
def unshare_portfolio_item(item_id: str,
                           current_user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    try:
        row = portfolio.unshare_item(db, item_id=item_id, user_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "shared_with": row.shared_with}


@router.post("/portfolio/items/{item_id}/verify")
def verify_portfolio_item(item_id: str, method: str = "supervisor",
                          current_user: User = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    try:
        row = portfolio.verify_item(db, item_id=item_id, verifier_id=current_user.id,
                                    method=method)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "verified": row.verified,
            "verification_code": row.verification_code}


@router.get("/portfolio/verify/{code}")
def verify_portfolio_code(code: str, db: Session = Depends(get_db)):
    return portfolio.verify_by_code(db, code)


@router.delete("/portfolio/items/{item_id}")
def delete_portfolio_item(item_id: str,
                          current_user: User = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    try:
        portfolio.remove_item(db, item_id=item_id, user_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"status": "deleted"}


# ============================================================================
# Innovation — problems
# ============================================================================

@router.post("/problems", status_code=201)
def register_problem(payload: s.ProblemCreate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    row = innov.register_problem(
        db, submitter_id=current_user.id, title=payload.title,
        description=payload.description, domain=payload.domain,
        origin_type=payload.origin_type, beneficiary=payload.beneficiary,
        impact_statement=payload.impact_statement,
        institution_id=payload.institution_id)
    return {"id": row.id, "status": row.status}


@router.post("/problems/{problem_id}/validate")
def validate_problem(problem_id: str, payload: s.ProblemValidate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = innov.validate_problem(
            db, problem_id=problem_id, actor_id=current_user.id,
            approved=payload.approved, notes=payload.notes,
            make_public=payload.make_public)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/problems")
def browse_problems(domain: str | None = None, status: str | None = None,
                    search: str | None = None, limit: int = Query(50, ge=1, le=200),
                    db: Session = Depends(get_db)):
    rows = innov.browse_problems(db, domain=domain, status=status, search=search,
                                 limit=limit)
    return [
        {"id": r.id, "title": r.title, "domain": r.domain, "status": r.status,
         "impact_statement": r.impact_statement, "claimed_by": r.claimed_by}
        for r in rows
    ]


@router.post("/problems/{problem_id}/claim")
def claim_problem(problem_id: str, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = innov.claim_problem(db, problem_id=problem_id, user_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/problems/{problem_id}/link/{project_id}")
def link_problem(problem_id: str, project_id: str,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        p = innov.link_project_to_problem(
            db, problem_id=problem_id, project_id=project_id, actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"project_id": p.id, "origin": p.origin}


@router.post("/problems/{problem_id}/addressed")
def mark_addressed(problem_id: str, notes: str | None = None,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = innov.mark_problem_addressed(db, problem_id=problem_id,
                                          actor_id=current_user.id, notes=notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


# ============================================================================
# Innovation — challenges
# ============================================================================

@router.post("/challenges", status_code=201)
def create_challenge(payload: s.ChallengeCreate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = innov.create_challenge(
            db, creator_id=current_user.id, title=payload.title,
            description=payload.description, domain=payload.domain,
            institution_id=payload.institution_id,
            problem_statement_id=payload.problem_statement_id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.patch("/challenges/{challenge_id}")
def configure_challenge(challenge_id: str, payload: s.ChallengeConfigure,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = innov.configure_challenge(
            db, challenge_id=challenge_id, actor_id=current_user.id,
            **payload.model_dump())
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/challenges/{challenge_id}/publish")
def publish_challenge(challenge_id: str,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = innov.publish_challenge(db, challenge_id=challenge_id,
                                      actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/challenges/{challenge_id}/register")
def register_challenge(challenge_id: str,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = innov.register_for_challenge(db, challenge_id=challenge_id,
                                          user_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/challenges/{challenge_id}/teams", status_code=201)
def create_challenge_team(challenge_id: str, payload: s.ChallengeTeamCreate,
                          current_user: User = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    try:
        row = innov.create_challenge_team(
            db, challenge_id=challenge_id, leader_id=current_user.id,
            name=payload.name, description=payload.description,
            project_id=payload.project_id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/challenge-teams/{team_id}/join")
def join_challenge_team(team_id: str, payload: s.ChallengeTeamJoin,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = innov.join_challenge_team(db, team_id=team_id,
                                        user_id=current_user.id, role=payload.role)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "team_id": row.team_id}


@router.post("/challenges/{challenge_id}/submissions", status_code=201)
def challenge_submit(challenge_id: str, payload: s.ChallengeSubmit,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = innov.submit_to_challenge(
            db, challenge_id=challenge_id, team_id=payload.team_id,
            actor_id=current_user.id, title=payload.title,
            summary=payload.summary, artifacts=payload.artifacts)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/challenges/{challenge_id}/experts", status_code=201)
def invite_expert(challenge_id: str, payload: s.ExpertInvite,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = innov.invite_expert(
            db, challenge_id=challenge_id, actor_id=current_user.id,
            expert_user_id=payload.expert_user_id, panel_role=payload.panel_role,
            expertise=payload.expertise)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/challenge-experts/{expert_id}/respond")
def respond_expert(expert_id: str, accept: bool = Query(...),
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = innov.respond_expert_invitation(
            db, expert_id=expert_id, actor_id=current_user.id, accept=accept)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/challenge-submissions/{submission_id}/reviews", status_code=201)
def submit_expert_review(submission_id: str, payload: s.ExpertReview,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    try:
        row = innov.submit_expert_review(
            db, submission_id=submission_id, actor_id=current_user.id,
            criteria=payload.criteria, comments=payload.comments)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "score": float(row.score) if row.score is not None else None}


@router.post("/challenges/{challenge_id}/aggregate")
def aggregate_scores(challenge_id: str,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        return innov.aggregate_challenge_scores(db, challenge_id=challenge_id)
    except ProjectError as e:
        _err(e)


# ============================================================================
# Testing, awards, incubation
# ============================================================================

@router.post("/projects/{project_id}/test-plans", status_code=201)
def create_test_plan(project_id: str, payload: s.TestPlanCreate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = innov.create_test_plan(
            db, project_id=project_id, actor_id=current_user.id, title=payload.title,
            objectives=payload.objectives, test_cases=payload.test_cases,
            environment=payload.environment)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/projects/{project_id}/test-runs", status_code=201)
def execute_test_run(project_id: str, payload: s.TestRunCreate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = innov.execute_test_run(
            db, project_id=project_id, actor_id=current_user.id,
            test_plan_id=payload.test_plan_id, results=payload.results,
            notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "passed": row.passed, "failed": row.failed,
            "blocked": row.blocked}


@router.get("/projects/{project_id}/test-runs")
def list_test_runs(project_id: str, current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        rows = innov.list_test_runs(db, project_id=project_id, viewer_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return [
        {"id": r.id, "passed": r.passed, "failed": r.failed, "blocked": r.blocked,
         "notes": r.notes, "created_at": r.created_at}
        for r in rows
    ]


@router.post("/awards", status_code=201)
def issue_award(payload: s.AwardCreate,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = innov.issue_award(
            db, actor_id=current_user.id, title=payload.title,
            award_type=payload.award_type, project_id=payload.project_id,
            challenge_id=payload.challenge_id, team_id=payload.team_id,
            recipient_user_id=payload.recipient_user_id,
            description=payload.description, position=payload.position)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "verification_code": row.verification_code,
            "status": row.status}


@router.get("/awards/verify/{code}")
def verify_award(code: str, verifier_name: str | None = None,
                 db: Session = Depends(get_db)):
    return innov.verify_award(db, code=code, verifier_name=verifier_name)


@router.get("/awards")
def award_history(user_id: str | None = None, project_id: str | None = None,
                  db: Session = Depends(get_db)):
    rows = innov.award_history(db, user_id=user_id, project_id=project_id)
    return [
        {"id": r.id, "title": r.title, "type": r.award_type, "status": r.status,
         "issued_at": r.issued_at, "verification_code": r.verification_code}
        for r in rows
    ]


@router.post("/awards/{award_id}/revoke")
def revoke_award(award_id: str, payload: s.ReasonRequest,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = innov.revoke_award(db, award_id=award_id, actor_id=current_user.id,
                                 reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/projects/{project_id}/incubation", status_code=201)
def refer_incubation(project_id: str, payload: s.IncubationReferralCreate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = innov.refer_to_incubation(
            db, project_id=project_id, actor_id=current_user.id,
            program_name=payload.program_name, program_type=payload.program_type,
            rationale=payload.rationale, milestones=payload.milestones,
            external_contact=payload.external_contact)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/incubation/{referral_id}/milestone")
def update_incubation_milestone(referral_id: str,
                                payload: s.IncubationMilestoneUpdate,
                                current_user: User = Depends(get_current_user),
                                db: Session = Depends(get_db)):
    try:
        row = innov.update_incubation_milestone(
            db, referral_id=referral_id, actor_id=current_user.id,
            milestone_index=payload.milestone_index, status=payload.status,
            notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


# ============================================================================
# Showcase + sponsorship
# ============================================================================

@router.put("/projects/{project_id}/pitch-card")
def upsert_pitch_card(project_id: str, payload: s.PitchCardUpsert,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = showcase.upsert_pitch_card(
            db, project_id=project_id, actor_id=current_user.id,
            **payload.model_dump())
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/showcase")
def browse_showcase(domain: str | None = None, project_type: str | None = None,
                    tag: str | None = None, seeking: str | None = None,
                    institution_id: str | None = None, search: str | None = None,
                    limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0),
                    db: Session = Depends(get_db)):
    return showcase.browse_showcase(
        db, domain=domain, project_type=project_type, tag=tag, seeking=seeking,
        institution_id=institution_id, search=search, limit=limit, offset=offset)


@router.post("/projects/{project_id}/publication-requests", status_code=201)
def request_publication(project_id: str,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = showcase.request_publication(db, project_id=project_id,
                                          actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/publication-requests/{request_id}/consent")
def team_consent(request_id: str, payload: s.TeamConsent,
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    try:
        row = showcase.record_team_consent(
            db, request_id=request_id, user_id=current_user.id,
            granted=payload.granted, comment=payload.comment)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/publication-requests/{request_id}/institution-review")
def institution_review(request_id: str, payload: s.PublicationReview,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = showcase.institution_review(
            db, request_id=request_id, actor_id=current_user.id,
            approved=payload.approved, notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/publication-requests/{request_id}/publish")
def platform_publish(request_id: str, payload: s.PublicationReview,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = showcase.platform_publish(
            db, request_id=request_id, actor_id=current_user.id,
            approve=payload.approved, notes=payload.notes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/projects/{project_id}/unpublish")
def unpublish(project_id: str, payload: s.UnpublishRequest,
              current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    try:
        row = showcase.unpublish(db, project_id=project_id, actor_id=current_user.id,
                                 reason=payload.reason, forced=payload.forced)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/projects/{project_id}/sponsorships", status_code=201)
def accept_sponsorship(project_id: str, payload: s.SponsorshipAccept,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = showcase.accept_sponsor_request(
            db, project_id=project_id, actor_id=current_user.id,
            **payload.model_dump())
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/sponsorships/{sponsorship_id}/acknowledge")
def acknowledge_sponsorship(sponsorship_id: str,
                            current_user: User = Depends(get_current_user),
                            db: Session = Depends(get_db)):
    try:
        row = showcase.acknowledge_institution(
            db, sponsorship_id=sponsorship_id, actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/sponsorships/{sponsorship_id}/seating", status_code=201)
def convene_seating(sponsorship_id: str, payload: s.SeatingConvene,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = showcase.convene_seating(
            db, sponsorship_id=sponsorship_id, actor_id=current_user.id,
            scheduled_at=payload.scheduled_at, participants=payload.participants,
            agenda=payload.agenda)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/sponsorship-seatings/{seating_id}/outcome")
def seating_outcome(seating_id: str, payload: s.SeatingOutcome,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = showcase.record_seating_outcome(
            db, seating_id=seating_id, actor_id=current_user.id,
            outcomes=payload.outcomes)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/sponsorships/{sponsorship_id}/agreement", status_code=201)
def create_agreement(sponsorship_id: str, payload: s.LetterCreate,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = showcase.create_letter_of_agreement(
            db, sponsorship_id=sponsorship_id, actor_id=current_user.id,
            contents=payload.contents, document_url=payload.document_url)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/agreements/{letter_id}/forward")
def forward_agreement(letter_id: str,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = showcase.forward_agreement(db, letter_id=letter_id,
                                        actor_id=current_user.id)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/sponsorships/{sponsorship_id}/witness")
def witness_agreement(sponsorship_id: str, payload: s.WitnessRequest,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        return showcase.witness_agreement(
            db, sponsorship_id=sponsorship_id, actor_id=current_user.id,
            letter_id=payload.letter_id, notes=payload.notes)
    except ProjectError as e:
        _err(e)


@router.get("/sponsorships/{sponsorship_id}/dashboard")
def sponsor_dashboard(sponsorship_id: str,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        return showcase.sponsor_dashboard(db, sponsorship_id=sponsorship_id)
    except ProjectError as e:
        _err(e)


@router.post("/sponsorships/{sponsorship_id}/terminate")
def terminate_sponsorship(sponsorship_id: str, payload: s.ReasonRequest,
                          current_user: User = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    try:
        row = showcase.termination(db, sponsorship_id=sponsorship_id,
                                  actor_id=current_user.id, reason=payload.reason)
    except ProjectError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


# ============================================================================
# AI
# ============================================================================

@router.post("/projects/ai/ideas")
def ai_ideas(payload: s.IdeaRequest,
             current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    try:
        return ai_svc.suggest_ideas(
            db, user_id=current_user.id, domain=payload.domain,
            interests=payload.interests, count=payload.count)
    except ProjectError as e:
        _err(e)


@router.post("/projects/{project_id}/ai/plan")
def ai_plan(project_id: str, current_user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    try:
        return ai_svc.plan_project(db, project_id=project_id, user_id=current_user.id)
    except ProjectError as e:
        _err(e)


@router.post("/project-documentation/{documentation_id}/ai/review")
def ai_review(documentation_id: str,
              current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    try:
        return ai_svc.review_documentation(
            db, documentation_id=documentation_id, user_id=current_user.id)
    except ProjectError as e:
        _err(e)


@router.post("/projects/{project_id}/ai/code")
def ai_code(project_id: str, payload: s.CodeSuggestionRequest,
            current_user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    try:
        return ai_svc.suggest_code(
            db, project_id=project_id, user_id=current_user.id,
            question=payload.question, language=payload.language)
    except ProjectError as e:
        _err(e)


@router.post("/projects/{project_id}/ai/tests")
def ai_tests(project_id: str, payload: s.TestSuggestionRequest,
             current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    try:
        return ai_svc.suggest_tests(
            db, project_id=project_id, user_id=current_user.id,
            description=payload.description)
    except ProjectError as e:
        _err(e)


@router.post("/projects/{project_id}/ai/presentation")
def ai_presentation(project_id: str,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        return ai_svc.build_presentation(db, project_id=project_id,
                                        user_id=current_user.id)
    except ProjectError as e:
        _err(e)


@router.post("/projects/{project_id}/ai/summary")
def ai_summary(project_id: str, current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    try:
        return ai_svc.summarize_progress(db, project_id=project_id,
                                        user_id=current_user.id)
    except ProjectError as e:
        _err(e)
