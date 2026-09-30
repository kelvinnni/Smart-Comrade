"""
Module 006 — showcase preparation (Group O) and sponsorship governance
(Part XV).

Publication is consent-gated: the owner requests, every team member must
consent, the institution reviews, the platform confirms. Sponsorship is
witness-based governance — Regional and Super Admin witness, they do not
approve.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.project import (
    Project, ProjectConsent, ProjectMember, ProjectMilestone,
)
from app.models.project_innovation import (
    LetterOfAgreement, PitchCard, PublicationRequest, Sponsorship,
    SponsorshipSeating, SponsorshipWitness,
)
from app.models.user import User
from app.services import project_notification_service as pnotify
from app.services import project_service as project_svc
from app.services.project_service import ProjectError


def _now() -> datetime:
    return datetime.now(timezone.utc)


DISCOVERY_FILTERS = ("domain", "project_type", "tags", "seeking", "institution")


# ============================================================================
# O1 — Pitch card
# ============================================================================

def upsert_pitch_card(
    db: Session, *, project_id: str, actor_id: str, public_title: str,
    public_summary: str | None = None, problem_solved: str | None = None,
    preview_image_url: str | None = None, demo_url: str | None = None,
    tags: list | None = None, domain: str | None = None, seeking: list | None = None,
) -> PitchCard:
    project = project_svc._require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    row = (
        db.query(PitchCard)
        .filter(PitchCard.project_id == project_id)
        .order_by(PitchCard.created_at.desc())
        .first()
    )
    if row:
        row.public_title = public_title
        row.public_summary = public_summary
        row.problem_solved = problem_solved
        row.preview_image_url = preview_image_url or row.preview_image_url
        row.demo_url = demo_url or row.demo_url
        row.tags = tags if tags is not None else row.tags
        row.domain = domain or row.domain
        row.seeking = seeking if seeking is not None else row.seeking
    else:
        row = PitchCard(
            project_id=project_id, created_by=actor_id, public_title=public_title,
            public_summary=public_summary, problem_solved=problem_solved,
            preview_image_url=preview_image_url, demo_url=demo_url,
            tags=tags or [], domain=domain or project.domain, seeking=seeking or [],
            status="draft",
        )
        db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_pitch_card(db: Session, project_id: str) -> PitchCard | None:
    return (
        db.query(PitchCard)
        .filter(PitchCard.project_id == project_id)
        .order_by(PitchCard.created_at.desc())
        .first()
    )


# ============================================================================
# O2 — Publication request (consent chain)
# ============================================================================

def request_publication(
    db: Session, *, project_id: str, actor_id: str,
) -> PublicationRequest:
    project = project_svc._require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    card = get_pitch_card(db, project_id)
    if not card:
        raise ProjectError("Create a pitch card before requesting publication.", 409)
    if not card.public_summary:
        raise ProjectError("The pitch card needs a public summary.", 409)

    existing = (
        db.query(PublicationRequest)
        .filter(
            PublicationRequest.project_id == project_id,
            PublicationRequest.status.in_(("pending_review", "approved", "published")),
        )
        .first()
    )
    if existing:
        raise ProjectError("A publication request is already open for this project.", 409)

    member_ids = pnotify.team_ids(db, project, include_supervisor=False)
    consents = [
        {"user_id": uid, "status": "granted", "at": _now().isoformat()}
        for uid in pnotify.team_ids(db, project, include_supervisor=False)
        if uid == actor_id
    ]
    for uid in member_ids:
        pnotify.record_consent(
            db, object_type="project", object_id=project_id, user_id=uid,
            party_role="member", consent_type="publication",
            status="granted" if uid == actor_id else "pending",
        )

    row = PublicationRequest(
        project_id=project_id, pitch_card_id=card.id, requested_by=actor_id,
        status="pending_review", team_consents=consents,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.publication.requested",
        subject=f"Consent needed: publish {project.title}",
        recipients=[uid for uid in member_ids if uid != actor_id],
        body="Your teammate asked to publish this project on the showcase. "
             "Your consent is required.",
        link_url=f"/projects/{project.id}/publication",
    )
    return row


def record_team_consent(
    db: Session, *, request_id: str, user_id: str, granted: bool,
    comment: str | None = None,
) -> PublicationRequest:
    row = db.query(PublicationRequest).filter(PublicationRequest.id == request_id).first()
    if not row:
        raise ProjectError("Publication request not found.", 404)
    project = project_svc._require(db, row.project_id)
    if not project_svc.member_of(db, row.project_id, user_id):
        raise ProjectError("Only team members may consent.", 403)

    pnotify.record_consent(
        db, object_type="project", object_id=row.project_id, user_id=user_id,
        party_role="member", consent_type="publication",
        status="granted" if granted else "withdrawn",
    )
    consents = [c for c in (row.team_consents or []) if c.get("user_id") != user_id]
    consents.append({
        "user_id": user_id, "status": "granted" if granted else "withdrawn",
        "at": _now().isoformat(), "comment": comment,
    })
    row.team_consents = consents
    db.commit()
    db.refresh(row)
    return row


def institution_review(
    db: Session, *, request_id: str, actor_id: str, approved: bool,
    notes: str | None = None,
) -> PublicationRequest:
    row = db.query(PublicationRequest).filter(PublicationRequest.id == request_id).first()
    if not row:
        raise ProjectError("Publication request not found.", 404)
    if not (project_svc.is_institution_admin(db, actor_id)
            or project_svc.is_platform_admin(db, actor_id)):
        raise ProjectError("Only institution or platform administration may review publication.", 403)

    row.institution_review = {
        "reviewer_id": actor_id, "approved": approved, "notes": notes,
        "at": _now().isoformat(),
    }
    if not approved:
        row.status = "rejected"
        row.decision_reason = notes or "Rejected at institution review."
    db.commit()
    db.refresh(row)
    return row


def platform_publish(
    db: Session, *, request_id: str, actor_id: str, approve: bool = True,
    notes: str | None = None,
) -> PublicationRequest:
    row = db.query(PublicationRequest).filter(PublicationRequest.id == request_id).first()
    if not row:
        raise ProjectError("Publication request not found.", 404)
    if not project_svc.is_platform_admin(db, actor_id):
        raise ProjectError("Only platform administration may publish to the showcase.", 403)

    project = project_svc._require(db, row.project_id)

    if not approve:
        row.status = "rejected"
        row.decision_reason = notes or "Rejected at platform review."
        row.platform_review = {"reviewer_id": actor_id, "approved": False, "notes": notes}
        db.commit()
        db.refresh(row)
        pnotify.emit(
            db, project=project, event_key="project.publication.rejected",
            subject=f"Publication declined for {project.title}",
            recipients=pnotify.team_ids(db, project), body=row.decision_reason)
        return row

    # Consent chain must be complete.
    status = pnotify.consent_status(
        db, object_type="project", object_id=project.id, consent_type="publication")
    if not status["all_granted"]:
        raise ProjectError("All team members must consent before publication.", 409)
    if not (row.institution_review or {}).get("approved"):
        raise ProjectError("Institution review has not approved this publication.", 409)

    row.status = "published"
    row.published_at = _now()
    row.platform_review = {"reviewer_id": actor_id, "approved": True, "notes": notes,
                           "at": _now().isoformat()}

    card = db.query(PitchCard).filter(PitchCard.id == row.pitch_card_id).first()
    if card:
        card.status = "published"
        card.published_at = _now()
    project.is_external_visible = True
    project.visibility = "public"
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.publication.approved",
        subject=f"{project.title} is now on the showcase",
        recipients=pnotify.team_ids(db, project),
        body="Your pitch card is publicly visible.",
        link_url=f"/showcase/{card.id if card else ''}",
    )
    return row


def unpublish(
    db: Session, *, project_id: str, actor_id: str, reason: str,
    forced: bool = False,
) -> PublicationRequest:
    row = (
        db.query(PublicationRequest)
        .filter(
            PublicationRequest.project_id == project_id,
            PublicationRequest.status == "published",
        )
        .order_by(PublicationRequest.created_at.desc())
        .first()
    )
    if not row:
        raise ProjectError("This project is not published.", 404)

    project = project_svc._require(db, project_id)
    if not forced:
        project_svc.assert_can_manage(db, project, actor_id)
    elif not (project_svc.is_platform_admin(db, actor_id)
              or project_svc.is_institution_admin(db, actor_id)):
        raise ProjectError("Only administration may force-unpublish.", 403)

    row.status = "unpublished"
    row.unpublished_at = _now()
    row.unpublish_reason = reason
    row.unpublish_forced_by = actor_id if forced else None
    if row.pitch_card_id:
        card = db.query(PitchCard).filter(PitchCard.id == row.pitch_card_id).first()
        if card:
            card.status = "unpublished"
    project.is_external_visible = False
    db.commit()
    db.refresh(row)

    pnotify.emit(
        db, project=project, event_key="project.publication.unpublished",
        subject=f"{project.title} was unpublished",
        recipients=pnotify.team_ids(db, project),
        body=reason,
    )
    return row


# ============================================================================
# O4 / V — Public showcase discovery
# ============================================================================

def browse_showcase(
    db: Session, *, domain: str | None = None, project_type: str | None = None,
    tag: str | None = None, seeking: str | None = None,
    institution_id: str | None = None, search: str | None = None,
    limit: int = 30, offset: int = 0,
) -> list[dict]:
    """
    Public surface. Returns only what an external user is allowed to see
    (Part V §5.2) — never internal milestones, evaluations or members.
    """
    q = (
        db.query(PitchCard)
        .join(Project, PitchCard.project_id == Project.id)
        .filter(PitchCard.status == "published", Project.is_external_visible.is_(True))
    )
    if domain:
        q = q.filter(PitchCard.domain == domain)
    if project_type:
        q = q.filter(Project.project_type == project_type)
    if institution_id:
        q = q.filter(Project.institution_id == institution_id)
    if search:
        like = f"%{search}%"
        q = q.filter(or_(PitchCard.public_title.ilike(like),
                         PitchCard.public_summary.ilike(like)))

    rows = q.order_by(PitchCard.published_at.desc()).limit(limit + 40).offset(offset).all()

    out: list[dict] = []
    for card in rows:
        if tag and tag not in (card.tags or []):
            continue
        if seeking and seeking not in (card.seeking or []):
            continue
        project = db.query(Project).filter(Project.id == card.project_id).first()
        completion = 0
        milestones_total = db.query(ProjectMilestone).filter(
            ProjectMilestone.project_id == card.project_id).count()
        milestones_done = db.query(ProjectMilestone).filter(
            ProjectMilestone.project_id == card.project_id,
            ProjectMilestone.status == "reviewed").count()
        if milestones_total:
            completion = int(round(100 * milestones_done / milestones_total))
        out.append({
            "pitch_card_id": card.id,
            "project_id": card.project_id,
            "public_title": card.public_title,
            "public_summary": card.public_summary,
            "problem_solved": card.problem_solved,
            "preview_image_url": card.preview_image_url,
            "demo_url": card.demo_url,
            "tags": card.tags or [],
            "domain": card.domain,
            "seeking": card.seeking or [],
            "project_type": project.project_type if project else None,
            "institution_name": _institution_name(db, project),
            "milestone_completion_pct": completion,
            "published_at": card.published_at,
        })
        if len(out) >= limit:
            break
    return out


def _institution_name(db: Session, project: Project | None) -> str | None:
    if not project or not project.institution_id:
        return None
    from app.models.academic import Institution

    inst = db.query(Institution).filter(Institution.id == project.institution_id).first()
    return inst.name if inst else None


# ============================================================================
# Part XV — Sponsorship governance
# ============================================================================

def accept_sponsor_request(
    db: Session, *, project_id: str, actor_id: str, sponsor_external_user_id: str,
    support_type: str, description: str | None = None, amount: float | None = None,
    currency: str = "KES", duration: str | None = None, terms: str | None = None,
    engagement_request_id: str | None = None,
) -> Sponsorship:
    project = project_svc._require(db, project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    row = Sponsorship(
        project_id=project_id, sponsor_user_id=sponsor_external_user_id,
        institution_id=project.institution_id,
        engagement_request_id=engagement_request_id,
        support_type=support_type, description=description, amount=amount,
        currency=currency, duration=duration, terms=terms, status="accepted",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return notify_institution(db, sponsorship_id=row.id, actor_id=actor_id)


def notify_institution(
    db: Session, *, sponsorship_id: str, actor_id: str,
) -> Sponsorship:
    row = _require_sponsorship(db, sponsorship_id)
    row.status = "notified"
    row.notified_institution_at = _now()

    recipients: list[str] = []
    if row.institution_id:
        from app.services.notification_service import users_with_roles

        recipients = [
            uid for uid in users_with_roles(db, ("institution_admin",))
        ]
    db.commit()
    db.refresh(row)

    if recipients:
        pnotify.emit(
            db, project=project_svc._require(db, row.project_id),
            event_key="project.sponsorship.accepted",
            subject="A sponsorship has been accepted for one of your projects",
            recipients=recipients,
            body=(f"Sponsor: {row.sponsor_user_id}. Support: {row.support_type}. "
                  f"Amount: {row.currency} {row.amount if row.amount is not None else '-'}."),
            force_send=True,
        )
    return row


def acknowledge_institution(
    db: Session, *, sponsorship_id: str, actor_id: str,
) -> Sponsorship:
    row = _require_sponsorship(db, sponsorship_id)
    if not (project_svc.is_institution_admin(db, actor_id)
            or project_svc.is_platform_admin(db, actor_id)):
        raise ProjectError("Only institution administration may acknowledge.", 403)
    row.institution_acknowledged_at = _now()
    db.commit()
    db.refresh(row)
    return row


def convene_seating(
    db: Session, *, sponsorship_id: str, actor_id: str, scheduled_at: datetime,
    participants: list, agenda: str | None = None,
) -> SponsorshipSeating:
    row = _require_sponsorship(db, sponsorship_id)
    project = project_svc._require(db, row.project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    seating = SponsorshipSeating(
        sponsorship_id=sponsorship_id, scheduled_at=scheduled_at,
        participants=participants, agenda=agenda, convened_by=actor_id,
        status="scheduled",
    )
    db.add(seating)
    row.status = "seating_convened"
    db.commit()
    db.refresh(seating)

    pnotify.emit(
        db, project=project, event_key="project.sponsorship.seating_convened",
        subject="Sponsorship seating scheduled",
        recipients=[p.get("user_id") for p in participants if p.get("user_id")],
        body=f"Seating scheduled for {scheduled_at.isoformat()}.",
    )
    return seating


def record_seating_outcome(
    db: Session, *, seating_id: str, actor_id: str, outcomes: str,
) -> SponsorshipSeating:
    seating = db.query(SponsorshipSeating).filter(SponsorshipSeating.id == seating_id).first()
    if not seating:
        raise ProjectError("Seating not found.", 404)
    row = _require_sponsorship(db, seating.sponsorship_id)
    project = project_svc._require(db, row.project_id)
    project_svc.assert_can_manage(db, project, actor_id)

    seating.held_at = seating.held_at or _now()
    seating.outcomes = outcomes
    seating.status = "held"
    db.commit()
    db.refresh(seating)
    return seating


def create_letter_of_agreement(
    db: Session, *, sponsorship_id: str, actor_id: str, contents: dict,
    document_url: str | None = None,
) -> LetterOfAgreement:
    row = _require_sponsorship(db, sponsorship_id)
    project = project_svc._require(db, row.project_id)
    if not (project_svc.is_owner(project, actor_id)
            or "leader" in project_svc.member_roles(db, project.id, actor_id)
            or project_svc.is_platform_admin(db, actor_id)):
        raise ProjectError("Only the project owner or a leader may produce the agreement.", 403)

    letter = LetterOfAgreement(
        sponsorship_id=sponsorship_id, document_url=document_url,
        contents=contents, created_by=actor_id, status="draft",
    )
    db.add(letter)
    db.commit()
    db.refresh(letter)
    return letter


def forward_agreement(
    db: Session, *, letter_id: str, actor_id: str,
) -> LetterOfAgreement:
    letter = db.query(LetterOfAgreement).filter(LetterOfAgreement.id == letter_id).first()
    if not letter:
        raise ProjectError("Letter of agreement not found.", 404)
    row = _require_sponsorship(db, letter.sponsorship_id)
    project = project_svc._require(db, row.project_id)

    if not (project_svc.is_owner(project, actor_id)
            or "leader" in project_svc.member_roles(db, project.id, actor_id)):
        raise ProjectError("The agreement must be forwarded through the Project Leader.", 403)

    letter.forwarded_by = actor_id
    letter.forwarded_at = _now()
    letter.status = "forwarded"
    row.status = "agreement_forwarded"
    db.commit()
    db.refresh(letter)

    # Witness distribution — Regional Admins and the Super Admin.
    from app.services.notification_service import users_with_roles

    watchers = list({
        *users_with_roles(db, ("regional_admin", "super_admin")),
    })
    for user_id in watchers:
        db.add(SponsorshipWitness(
            sponsorship_id=row.id, letter_id=letter.id, witness_user_id=user_id,
            witness_role="regional_admin" if user_id in users_with_roles(
                db, ("regional_admin",)) else "super_admin",
        ))
    db.commit()

    pnotify.emit(
        db, project=project, event_key="project.sponsorship.agreement_forwarded",
        subject=f"Sponsorship agreement to witness: {project.title}",
        recipients=watchers,
        body="A sponsorship letter of agreement has been forwarded for witnessing.",
        force_send=True,
    )
    return letter


def witness_agreement(
    db: Session, *, sponsorship_id: str, actor_id: str, letter_id: str | None = None,
    notes: str | None = None,
) -> dict:
    if not (project_svc.is_platform_admin(db, actor_id)
            or "regional_admin" in set(
                __import__("app.services.role_service", fromlist=["x"])
                .resolve_user_permissions(db, actor_id)[0] or [])):
        raise ProjectError("Only Regional or Super Admin may witness.", 403)

    row = _require_sponsorship(db, sponsorship_id)
    witness = (
        db.query(SponsorshipWitness)
        .filter(
            SponsorshipWitness.sponsorship_id == sponsorship_id,
            SponsorshipWitness.witness_user_id == actor_id,
        )
        .first()
    )
    if not witness:
        witness = SponsorshipWitness(
            sponsorship_id=sponsorship_id, letter_id=letter_id,
            witness_user_id=actor_id,
            witness_role="super_admin" if project_svc.is_platform_admin(db, actor_id) else "regional_admin",
        )
        db.add(witness)
    witness.witnessed_at = _now()
    witness.notes = notes
    witness.log_reference = f"WIT-{sponsorship_id[:8]}-{actor_id[:8]}"

    remaining = (
        db.query(SponsorshipWitness)
        .filter(
            SponsorshipWitness.sponsorship_id == sponsorship_id,
            SponsorshipWitness.witnessed_at.is_(None),
        )
        .count()
    )
    if remaining == 0:
        row.status = "active"
        if letter_id:
            letter = db.query(LetterOfAgreement).filter(LetterOfAgreement.id == letter_id).first()
            if letter:
                letter.status = "witnessed"
    db.commit()

    project = project_svc._require(db, row.project_id)
    pnotify.emit(
        db, project=project, event_key="project.sponsorship.witnessed",
        subject="Sponsorship agreement witnessed",
        recipients=pnotify.team_ids(db, project),
        body="The letter of agreement has been witnessed and the sponsorship is active."
        if row.status == "active" else "A witness has recorded the agreement.",
    )
    return {"sponsorship_id": sponsorship_id, "status": row.status,
            "witnessed_at": witness.witnessed_at, "log_reference": witness.log_reference}


def sponsor_dashboard(db: Session, *, sponsorship_id: str) -> dict:
    """
    Sponsor-visible aggregate. Deliberately excludes team identities,
    evaluations, individual contributions and private documentation.
    """
    row = _require_sponsorship(db, sponsorship_id)
    project = project_svc._require(db, row.project_id)

    milestones_total = db.query(ProjectMilestone).filter(
        ProjectMilestone.project_id == project.id).count()
    milestones_done = db.query(ProjectMilestone).filter(
        ProjectMilestone.project_id == project.id,
        ProjectMilestone.status == "reviewed").count()

    from app.models.project import ProjectProgressUpdate

    updates = (
        db.query(ProjectProgressUpdate)
        .filter(ProjectProgressUpdate.project_id == project.id)
        .order_by(ProjectProgressUpdate.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "sponsorship_id": row.id,
        "status": row.status,
        "support_type": row.support_type,
        "amount": float(row.amount) if row.amount is not None else None,
        "currency": row.currency,
        "project": {
            "id": project.id,
            "title": project.title,
            "status": project.status,
            "milestones_total": milestones_total,
            "milestones_completed": milestones_done,
            "milestone_completion_pct": (
                int(round(100 * milestones_done / milestones_total)) if milestones_total else 0
            ),
        },
        "progress_updates": [
            {"content": u.content, "at": u.created_at} for u in updates
        ],
        "acknowledgement": (
            f"This project is supported by {row.sponsor_user_id}."
            if row.status == "active" else None
        ),
    }


def termination(
    db: Session, *, sponsorship_id: str, actor_id: str, reason: str,
) -> Sponsorship:
    row = _require_sponsorship(db, sponsorship_id)
    project = project_svc._require(db, row.project_id)
    if not (project_svc.is_platform_admin(db, actor_id)
            or project_svc.is_owner(project, actor_id)):
        raise ProjectError("Only the owner or platform administration may terminate.", 403)
    row.status = "terminated"
    row.terms = (row.terms or "") + f"\n[terminated] {reason}"
    db.commit()
    db.refresh(row)
    pnotify.emit(
        db, project=project, event_key="project.sponsorship.terminated",
        subject="A sponsorship has been terminated",
        recipients=pnotify.team_ids(db, project), body=reason, force_send=True)
    return row


def _require_sponsorship(db: Session, sponsorship_id: str) -> Sponsorship:
    row = db.query(Sponsorship).filter(Sponsorship.id == sponsorship_id).first()
    if not row:
        raise ProjectError("Sponsorship not found.", 404)
    return row


# `or_` is used by browse_showcase above.
from sqlalchemy import or_  # noqa: E402
