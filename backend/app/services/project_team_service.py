"""
Module 006 — team formation and management (Group B) plus individual
contribution evaluation (G3).
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.project import (
    PROJECT_ROLES, Project, ProjectContributionScore, ProjectInvitation,
    ProjectJoinRequest, ProjectMember, ProjectPeerRating, ProjectRoleHistory,
)
from app.models.user import User
from app.services import project_notification_service as pnotify
from app.services import project_service as project_svc
from app.services.project_service import ProjectError


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _require(db: Session, project_id: str) -> Project:
    return project_svc._require(db, project_id)


def _display_name(db: Session, user_id: str) -> str:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return "A teammate"
    return f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username


def list_members(db: Session, project_id: str, *, status: str | None = None) -> list[ProjectMember]:
    q = db.query(ProjectMember).filter(ProjectMember.project_id == project_id)
    if status:
        q = q.filter(ProjectMember.status == status)
    return q.order_by(ProjectMember.created_at.asc()).all()


# ============================================================================
# B2 — Team invitation
# ============================================================================

def invite_member(
    db: Session, *, project_id: str, actor_id: str, invitee_id: str,
    proposed_role: str | None = None, message: str | None = None,
) -> ProjectInvitation:
    project = _require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    if proposed_role and proposed_role not in PROJECT_ROLES:
        raise ProjectError(f"Unknown role '{proposed_role}'.", 400)
    if project.team_status in ("closed", "dissolved"):
        raise ProjectError("This team is no longer accepting members.", 409)

    invitee = db.query(User).filter(User.id == invitee_id).first()
    if not invitee:
        raise ProjectError("Invitee not found.", 404)
    if project_svc.member_of(db, project_id, invitee_id):
        raise ProjectError("That user is already on the team.", 409)

    existing = (
        db.query(ProjectInvitation)
        .filter(
            ProjectInvitation.project_id == project_id,
            ProjectInvitation.invitee_id == invitee_id,
            ProjectInvitation.status == "pending",
        )
        .first()
    )
    if existing:
        raise ProjectError("An invitation is already pending for that user.", 409)

    invitation = ProjectInvitation(
        project_id=project_id, invitee_id=invitee_id, invited_by=actor_id,
        proposed_role=proposed_role, message=message, status="pending",
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)

    pnotify.emit(
        db, project=project, event_key="project.team.invited",
        subject=f"Invitation to join {project.title}",
        recipients=[invitee_id],
        body=message or f"You have been invited to join \"{project.title}\".",
        link_url=f"/projects/{project.id}/invitations",
    )
    return invitation


def respond_invitation(
    db: Session, *, invitation_id: str, invitee_id: str, accept: bool,
    reason: str | None = None,
) -> dict:
    invitation = (
        db.query(ProjectInvitation).filter(ProjectInvitation.id == invitation_id).first()
    )
    if not invitation:
        raise ProjectError("Invitation not found.", 404)
    if invitation.invitee_id != invitee_id:
        raise ProjectError("This invitation belongs to another user.", 403)
    if invitation.status != "pending":
        raise ProjectError("This invitation has already been answered.", 409)

    project = _require(db, invitation.project_id)
    invitation.status = "accepted" if accept else "declined"
    invitation.responded_at = _now()
    if not accept and reason:
        invitation.message = (invitation.message or "") + f"\n[declined] {reason}"
    db.commit()

    if accept:
        _upsert_member(
            db, project=project, user_id=invitee_id,
            roles=[invitation.proposed_role] if invitation.proposed_role else [],
            actor_id=invitation.invited_by,
        )
        pnotify.emit(
            db, project=project, event_key="project.team.joined",
            subject=f"{_display_name(db, invitee_id)} joined {project.title}",
            recipients=pnotify.team_ids(db, project),
            body="A new member joined the team.",
        )
    else:
        pnotify.emit(
            db, project=project, event_key="project.team.join_decided",
            subject=f"Invitation declined for {project.title}",
            recipients=[invitation.invited_by],
            body=reason or "The invitation was declined.",
        )
    return {"status": invitation.status, "project_id": project.id}


def withdraw_invitation(db: Session, *, invitation_id: str, actor_id: str) -> ProjectInvitation:
    invitation = (
        db.query(ProjectInvitation).filter(ProjectInvitation.id == invitation_id).first()
    )
    if not invitation:
        raise ProjectError("Invitation not found.", 404)
    project = _require(db, invitation.project_id)
    project_svc.assert_can_manage(db, project, actor_id)
    invitation.status = "withdrawn"
    invitation.responded_at = _now()
    db.commit()
    db.refresh(invitation)
    return invitation


# ============================================================================
# B1 — Team formation / join requests
# ============================================================================

def _upsert_member(
    db: Session, *, project: Project, user_id: str, roles: list[str],
    actor_id: str, is_external: bool = False, external_user_id: str | None = None,
) -> ProjectMember:
    row = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == user_id)
        .first()
    )
    if row:
        row.status = "active"
        row.left_at = None
        row.roles = sorted(set((row.roles or []) + list(roles)))
        row.is_external = is_external or row.is_external
        row.external_user_id = external_user_id or row.external_user_id
    else:
        row = ProjectMember(
            project_id=project.id, user_id=user_id, roles=sorted(set(roles)),
            status="active", joined_at=_now(), is_external=is_external,
            external_user_id=external_user_id,
        )
        db.add(row)

    for role in roles:
        db.add(ProjectRoleHistory(
            project_id=project.id, user_id=user_id, role=role,
            assigned_by=actor_id,
        ))

    if project.status == "proposed":
        project.status = "active"
    project.last_activity_at = _now()
    db.commit()
    db.refresh(row)
    return row


def add_member(
    db: Session, *, project_id: str, actor_id: str, user_id: str,
    roles: list[str] | None = None,
) -> ProjectMember:
    """Assignment-based or direct add (B1)."""
    project = _require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)
    if not db.query(User).filter(User.id == user_id).first():
        raise ProjectError("User not found.", 404)
    if roles:
        for role in roles:
            if role not in PROJECT_ROLES:
                raise ProjectError(f"Unknown role '{role}'.", 400)
    row = _upsert_member(db, project=project, user_id=user_id,
                         roles=roles or [], actor_id=actor_id)
    pnotify.emit(
        db, project=project, event_key="project.team.joined",
        subject=f"You joined {project.title}",
        recipients=[user_id],
        body="You have been added to the project team.",
        link_url=f"/projects/{project.id}",
    )
    return row


def request_join(
    db: Session, *, project_id: str, applicant_id: str, recruitment_mode: str,
    motivation: str | None = None, skills: list | None = None,
    requested_role: str | None = None,
) -> ProjectJoinRequest:
    project = _require(db, project_id)
    if project_svc.member_of(db, project_id, applicant_id):
        raise ProjectError("You are already on this team.", 409)
    if project.team_status in ("closed", "dissolved", "complete"):
        raise ProjectError("This team is not accepting new members.", 409)
    if recruitment_mode not in (project.recruitment_modes or []):
        raise ProjectError(
            f"Recruitment mode '{recruitment_mode}' is not enabled for this project.", 409)

    existing = (
        db.query(ProjectJoinRequest)
        .filter(
            ProjectJoinRequest.project_id == project_id,
            ProjectJoinRequest.applicant_id == applicant_id,
            ProjectJoinRequest.status == "pending",
        )
        .first()
    )
    if existing:
        raise ProjectError("You already have a pending request for this project.", 409)

    row = ProjectJoinRequest(
        project_id=project_id, applicant_id=applicant_id,
        recruitment_mode=recruitment_mode, motivation=motivation,
        skills=skills or [], requested_role=requested_role, status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.team.join_requested",
        subject=f"Join request for {project.title}",
        recipients=pnotify.owner_and_supervisor(project),
        body=f"{_display_name(db, applicant_id)} requested to join.",
        link_url=f"/projects/{project.id}/requests",
    )
    return row


def decide_join_request(
    db: Session, *, request_id: str, actor_id: str, accept: bool,
    reason: str | None = None,
) -> ProjectJoinRequest:
    row = db.query(ProjectJoinRequest).filter(ProjectJoinRequest.id == request_id).first()
    if not row:
        raise ProjectError("Join request not found.", 404)
    project = _require(db, row.project_id)
    project_svc.assert_can_manage(db, project, actor_id)
    if row.status != "pending":
        raise ProjectError("This request has already been decided.", 409)

    row.status = "accepted" if accept else "declined"
    row.decided_by = actor_id
    row.decided_at = _now()
    row.decision_reason = reason
    db.commit()
    db.refresh(row)

    if accept:
        _upsert_member(
            db, project=project, user_id=row.applicant_id,
            roles=[row.requested_role] if row.requested_role else [],
            actor_id=actor_id,
        )
    pnotify.emit(
        db, project=project, event_key="project.team.join_decided",
        subject=f"Your request for {project.title} was {'accepted' if accept else 'declined'}",
        recipients=[row.applicant_id],
        body=reason or ("Welcome to the team." if accept else "The request was declined."),
        link_url=f"/projects/{project.id}",
    )
    return row


# ============================================================================
# B3 — Role assignment
# ============================================================================

def assign_roles(
    db: Session, *, project_id: str, actor_id: str, user_id: str,
    roles: list[str], replace: bool = True,
) -> ProjectMember:
    project = _require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)
    for role in roles:
        if role not in PROJECT_ROLES:
            raise ProjectError(f"Unknown role '{role}'.", 400)

    row = project_svc.member_of(db, project_id, user_id)
    if not row:
        raise ProjectError("That user is not an active member.", 404)

    if replace:
        ended = set(row.roles or []) - set(roles)
        for role in ended:
            db.query(ProjectRoleHistory).filter(
                ProjectRoleHistory.project_id == project_id,
                ProjectRoleHistory.user_id == user_id,
                ProjectRoleHistory.role == role,
                ProjectRoleHistory.ended_at.is_(None),
            ).update({"ended_at": _now()})
        row.roles = sorted(set(roles))
    else:
        row.roles = sorted(set((row.roles or []) + list(roles)))

    for role in roles:
        db.add(ProjectRoleHistory(
            project_id=project_id, user_id=user_id, role=role, assigned_by=actor_id,
        ))
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.team.role_assigned",
        subject=f"Your role on {project.title} changed",
        recipients=[user_id],
        body=f"Roles: {', '.join(row.roles or [])}.",
    )
    return row


def team_history(db: Session, project_id: str) -> list[dict]:
    """Chronological team history (B5)."""
    events: list[dict] = []
    for row in (
        db.query(ProjectRoleHistory)
        .filter(ProjectRoleHistory.project_id == project_id)
        .order_by(ProjectRoleHistory.created_at.asc())
        .all()
    ):
        events.append({
            "type": "role_assigned", "user_id": row.user_id, "role": row.role,
            "at": row.created_at, "ended_at": row.ended_at,
        })
    for row in (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.created_at.asc())
        .all()
    ):
        if row.joined_at:
            events.append({"type": "joined", "user_id": row.user_id, "at": row.joined_at})
        if row.left_at:
            events.append({
                "type": "left", "user_id": row.user_id, "at": row.left_at,
                "reason": row.removal_reason,
            })
        if row.contribution_score is not None:
            events.append({
                "type": "contribution_scored", "user_id": row.user_id,
                "score": float(row.contribution_score),
            })
    events.sort(key=lambda e: (e.get("at") is None, e.get("at")))
    return events


# ============================================================================
# B4 — Member removal
# ============================================================================

def remove_member(
    db: Session, *, project_id: str, actor_id: str, user_id: str, reason: str,
    as_left: bool = False,
) -> ProjectMember:
    if not reason or len(reason.strip()) < 3:
        raise ProjectError("A reason is required to remove a member.", 400)
    project = _require(db, project_id)

    if not as_left:
        project_svc.assert_can_manage(db, project, actor_id)
    elif actor_id != user_id:
        raise ProjectError("You can only remove yourself.", 403)

    row = project_svc.member_of(db, project_id, user_id)
    if not row:
        raise ProjectError("That user is not an active member.", 404)
    if user_id == project.owner_id and not as_left:
        raise ProjectError("The project owner cannot be removed. Transfer ownership first.", 409)

    row.status = "left" if as_left else "removed"
    row.left_at = _now()
    row.removal_reason = reason
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.team.removed",
        subject=f"Removed from {project.title}",
        recipients=[user_id],
        body=f"You were removed from the team. Reason: {reason}",
    )
    pnotify.emit(
        db, project=project, event_key="project.team.removed.team",
        subject=f"{_display_name(db, user_id)} left {project.title}",
        recipients=pnotify.team_ids(db, project),
        body=reason,
    )
    return row


# ============================================================================
# G3 — Individual contribution evaluation
# ============================================================================

def set_contribution_score(
    db: Session, *, evaluation_id: str, actor_id: str, member_id: str,
    score: float, max_score: float | None = None, justification: str | None = None,
    evidence: dict | None = None,
) -> ProjectContributionScore:
    from app.models.project import ProjectEvaluation

    evaluation = db.query(ProjectEvaluation).filter(ProjectEvaluation.id == evaluation_id).first()
    if not evaluation:
        raise ProjectError("Evaluation not found.", 404)
    project = _require(db, evaluation.project_id)
    if not (project_svc.is_supervisor(project, actor_id)
            or project_svc.is_platform_admin(db, actor_id)
            or evaluation.evaluator_id == actor_id):
        raise ProjectError("Only the assigned evaluator or supervisor may score contributions.", 403)
    if not project_svc.member_of(db, project.id, member_id):
        raise ProjectError("That user is not a team member.", 404)

    row = (
        db.query(ProjectContributionScore)
        .filter(
            ProjectContributionScore.evaluation_id == evaluation_id,
            ProjectContributionScore.member_id == member_id,
        )
        .first()
    )
    if not row:
        row = ProjectContributionScore(
            project_id=project.id, evaluation_id=evaluation_id, member_id=member_id)
        db.add(row)
    row.score = score
    row.max_score = max_score
    row.justification = justification
    row.evidence = evidence

    member = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == member_id)
        .first()
    )
    if member:
        member.contribution_score = score
    db.commit()
    db.refresh(row)
    return row


def peer_rate(
    db: Session, *, project_id: str, rater_id: str, ratee_id: str,
    rating: float, comment: str | None = None,
) -> ProjectPeerRating:
    project = _require(db, project_id)
    if not project_svc.member_of(db, project_id, rater_id):
        raise ProjectError("Only team members may rate peers.", 403)
    if not project_svc.member_of(db, project_id, ratee_id):
        raise ProjectError("The rated user is not a team member.", 404)
    if rating < 0 or rating > 5:
        raise ProjectError("Rating must be between 0 and 5.", 400)

    row = (
        db.query(ProjectPeerRating)
        .filter(
            ProjectPeerRating.project_id == project_id,
            ProjectPeerRating.rater_id == rater_id,
            ProjectPeerRating.ratee_id == ratee_id,
        )
        .first()
    )
    if not row:
        row = ProjectPeerRating(project_id=project_id, rater_id=rater_id, ratee_id=ratee_id)
        db.add(row)
    row.rating = rating
    row.comment = comment
    db.commit()
    db.refresh(row)
    return row


def set_team_status(db: Session, *, project_id: str, actor_id: str, status: str) -> Project:
    allowed = ("forming", "open", "complete", "under_staffed", "closed", "dissolved")
    if status not in allowed:
        raise ProjectError(f"Unknown team status '{status}'.", 400)
    project = _require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)
    project.team_status = status
    db.commit()
    db.refresh(project)
    return project
