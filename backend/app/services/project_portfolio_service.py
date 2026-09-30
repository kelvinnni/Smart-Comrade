"""
Module 006 — student portfolio (Group H).

Curation, visibility, sharing and verification of completed work.
Only projects the student is a member of, and which are portfolio
eligible, can be curated.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.project import PortfolioItem, Project, ProjectMember
from app.services import project_service as project_svc
from app.services.project_service import ProjectError


def _now() -> datetime:
    return datetime.now(timezone.utc)


PORTFOLIO_VISIBILITIES = ("private", "shared", "public")


def add_item(
    db: Session, *, user_id: str, project_id: str | None = None,
    title: str, summary: str | None = None, item_type: str = "project",
    artifact_refs: list | None = None, visibility: str = "private",
) -> PortfolioItem:
    if visibility not in PORTFOLIO_VISIBILITIES:
        raise ProjectError(f"Unknown visibility '{visibility}'.", 400)

    if project_id:
        project = project_svc._require(db, project_id)
        member = (
            db.query(ProjectMember)
            .filter(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
                ProjectMember.status.in_(("active", "left")),
            )
            .first()
        )
        if not member:
            raise ProjectError("You can only curate projects you worked on.", 403)
        if not project.portfolio_eligible and project.status != "completed":
            raise ProjectError(
                "This project is not portfolio-eligible yet (not completed).", 409)

    existing = (
        db.query(PortfolioItem)
        .filter(
            PortfolioItem.user_id == user_id,
            PortfolioItem.project_id == project_id,
        )
        .first()
    ) if project_id else None

    if existing:
        existing.title = title
        existing.summary = summary
        existing.artifact_refs = artifact_refs or existing.artifact_refs
        existing.visibility = visibility
        db.commit()
        db.refresh(existing)
        return existing

    row = PortfolioItem(
        user_id=user_id, project_id=project_id, title=title, summary=summary,
        item_type=item_type, artifact_refs=artifact_refs or [],
        visibility=visibility, status="added",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_items(
    db: Session, *, user_id: str, include_private: bool = True,
) -> list[PortfolioItem]:
    q = db.query(PortfolioItem).filter(PortfolioItem.user_id == user_id)
    if not include_private:
        q = q.filter(PortfolioItem.visibility != "private")
    return q.order_by(PortfolioItem.created_at.desc()).all()


def set_visibility(
    db: Session, *, item_id: str, user_id: str, visibility: str,
) -> PortfolioItem:
    if visibility not in PORTFOLIO_VISIBILITIES:
        raise ProjectError(f"Unknown visibility '{visibility}'.", 400)
    row = _require_owned(db, item_id, user_id)
    row.visibility = visibility
    row.status = "visible" if visibility != "private" else "private"
    db.commit()
    db.refresh(row)
    return row


def share_item(
    db: Session, *, item_id: str, user_id: str, share_with: list[str],
) -> PortfolioItem:
    row = _require_owned(db, item_id, user_id)
    row.shared_with = sorted(set((row.shared_with or []) + list(share_with)))
    row.visibility = "shared" if row.visibility == "private" else row.visibility
    row.status = "shared"
    db.commit()
    db.refresh(row)
    return row


def unshare_item(db: Session, *, item_id: str, user_id: str) -> PortfolioItem:
    row = _require_owned(db, item_id, user_id)
    row.shared_with = []
    row.visibility = "private"
    row.status = "private"
    db.commit()
    db.refresh(row)
    return row


def verify_item(
    db: Session, *, item_id: str, verifier_id: str, method: str = "supervisor",
    notes: str | None = None,
) -> PortfolioItem:
    row = db.query(PortfolioItem).filter(PortfolioItem.id == item_id).first()
    if not row:
        raise ProjectError("Portfolio item not found.", 404)
    if not (row.project_id):
        raise ProjectError("Standalone portfolio items cannot be verified.", 400)

    project = project_svc._require(db, row.project_id)
    if not (project_svc.is_supervisor(project, verifier_id)
            or project_svc.is_platform_admin(db, verifier_id)
            or project_svc.is_institution_admin(db, verifier_id)):
        raise ProjectError("Only a supervisor or administrator may verify a portfolio item.", 403)

    row.verified = True
    row.verified_by = verifier_id
    row.verified_at = _now()
    row.verification_method = method
    row.verification_code = row.verification_code or _new_code("PF")
    db.commit()
    db.refresh(row)
    return row


def verify_by_code(db: Session, code: str) -> dict:
    row = (
        db.query(PortfolioItem)
        .filter(PortfolioItem.verification_code == code, PortfolioItem.verified.is_(True))
        .first()
    )
    if not row:
        return {"valid": False}
    return {
        "valid": True,
        "item_id": row.id,
        "user_id": row.user_id,
        "title": row.title,
        "verified_at": row.verified_at,
        "method": row.verification_method,
    }


def remove_item(db: Session, *, item_id: str, user_id: str) -> None:
    row = _require_owned(db, item_id, user_id)
    db.delete(row)
    db.commit()


def _require_owned(db: Session, item_id: str, user_id: str) -> PortfolioItem:
    row = db.query(PortfolioItem).filter(PortfolioItem.id == item_id).first()
    if not row:
        raise ProjectError("Portfolio item not found.", 404)
    if row.user_id != user_id:
        raise ProjectError("This portfolio item belongs to another user.", 403)
    return row


def _new_code(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(6).upper()}"
