"""Discovery endpoints shared by the student app surfaces.

* ``GET /search``  — one ranked, type-tagged result set across the modules the
  student can legitimately see. The student app falls back to its own composite
  search when this route is unavailable, so the contract has to stay simple:
  a flat list of rows with ``id``, ``title``, ``subtitle``, ``result_type`` and
  ``category``.
* ``POST /reports`` — a student flagging surfaced content for moderation.
* ``GET /reports/mine`` — the caller's own report history.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.announcement import OfficialAnnouncement
from app.models.content_report import ContentReport
from app.models.event import Event
from app.models.external_profile import ExternalProfile  # noqa: F401  (model import order)
from app.models.group import Group
from app.models.pwa_external import ExternalOpportunity
from app.models.user import User
from app.services import project_service as project_svc

router = APIRouter(tags=["Discovery"])


class ContentReportCreate(BaseModel):
    content_type: str = Field(..., min_length=2, max_length=32)
    content_id: str | None = Field(None, max_length=36)
    reason: str = Field(..., min_length=2, max_length=48)
    details: str | None = Field(None, max_length=2000)


def _clip(value: str | None, limit: int = 240) -> str:
    text = (value or "").strip()
    return text if len(text) <= limit else f"{text[: limit - 1]}…"


@router.get("/search")
def universal_search(
    q: str = Query(..., min_length=1, max_length=120),
    category: str | None = Query(None, max_length=32),
    limit: int = Query(10, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search announcements, events, projects, groups and opportunities.

    ``category`` is matched case-insensitively against the result type, so the
    app can send ``News``, ``Events``, ``Projects`` and so on without a second
    lookup table.
    """
    term = q.strip()
    if not term:
        return []
    pattern = f"%{term}%"
    wanted = (category or "").strip().lower()
    rows: list[dict] = []

    def include(kind: str, label: str) -> bool:
        if not wanted or wanted in ("all", "everything"):
            return True
        aliases = {
            "news": "announcement",
            "academics": "announcement",
            "group": "group",
            "groups": "group",
            "event": "event",
            "events": "event",
            "project": "project",
            "projects": "project",
            "opportunity": "opportunity",
            "opportunities": "opportunity",
        }
        return aliases.get(wanted, wanted) == kind

    if include("announcement", "News"):
        for row in (
            db.query(OfficialAnnouncement)
            .filter(
                OfficialAnnouncement.status == "published",
                OfficialAnnouncement.is_archived.is_(False),
                or_(
                    OfficialAnnouncement.title.ilike(pattern),
                    OfficialAnnouncement.content.ilike(pattern),
                ),
            )
            .order_by(OfficialAnnouncement.is_pinned.desc(),
                      OfficialAnnouncement.published_at.desc().nullslast())
            .limit(limit)
            .all()
        ):
            rows.append({
                "id": row.id,
                "title": row.title,
                "subtitle": _clip(row.content),
                "result_type": "Announcement",
                "category": "News",
                "meta": row.level,
                "created_at": row.published_at or row.created_at,
            })

    if include("event", "Events"):
        for row in (
            db.query(Event)
            .filter(
                Event.status == "published",
                or_(Event.title.ilike(pattern), Event.description.ilike(pattern)),
            )
            .order_by(Event.starts_at.asc())
            .limit(limit)
            .all()
        ):
            rows.append({
                "id": row.id,
                "title": row.title,
                "subtitle": _clip(row.description),
                "result_type": "Event",
                "category": "Events",
                "meta": row.event_type,
                "created_at": row.starts_at,
            })

    if include("project", "Projects"):
        for project in project_svc.discover(
            db, viewer_id=current_user.id, search=term, limit=limit,
        ):
            rows.append({
                "id": project.id,
                "title": project.title,
                "subtitle": _clip(project.description),
                "result_type": "Project",
                "category": "Projects",
                "meta": project.project_type,
                "created_at": project.created_at,
            })

    if include("group", "Groups"):
        for row in (
            db.query(Group)
            .filter(
                Group.status == "active",
                or_(Group.name.ilike(pattern), Group.description.ilike(pattern)),
            )
            .order_by(Group.name.asc())
            .limit(limit)
            .all()
        ):
            rows.append({
                "id": row.id,
                "title": row.name,
                "subtitle": _clip(row.description),
                "result_type": "Group",
                "category": "Groups",
                "meta": row.group_type,
                "created_at": row.created_at,
            })

    if include("opportunity", "Opportunities"):
        for row in (
            db.query(ExternalOpportunity)
            .filter(
                ExternalOpportunity.status == "published",
                or_(
                    ExternalOpportunity.title.ilike(pattern),
                    ExternalOpportunity.description.ilike(pattern),
                ),
            )
            .order_by(ExternalOpportunity.published_at.desc().nullslast())
            .limit(limit)
            .all()
        ):
            rows.append({
                "id": row.id,
                "title": row.title,
                "subtitle": _clip(row.description),
                "result_type": "Opportunity",
                "category": "Opportunities",
                "meta": row.opportunity_type,
                "created_at": row.published_at or row.created_at,
            })

    return rows[: limit * 3]


@router.post("/reports", status_code=201)
def create_content_report(
    payload: ContentReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.reason.lower() not in {
        "misleading information", "spam", "harassment", "hate speech",
        "academic integrity", "inappropriate content", "other",
        "misleading_information", "hate_speech", "academic_integrity",
        "inappropriate_content",
    }:
        raise HTTPException(400, "Unsupported report reason.")

    row = ContentReport(
        reporter_id=current_user.id,
        content_type=payload.content_type.strip().lower(),
        content_id=payload.content_id,
        reason=payload.reason.strip().lower().replace(" ", "_"),
        details=payload.details.strip() if payload.details else None,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "status": row.status,
        "content_type": row.content_type,
        "content_id": row.content_id,
        "message": "Report submitted for moderation review.",
    }


@router.get("/reports/mine")
def my_content_reports(
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ContentReport)
        .filter(ContentReport.reporter_id == current_user.id)
        .order_by(ContentReport.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "content_type": r.content_type,
            "content_id": r.content_id,
            "reason": r.reason,
            "details": r.details,
            "status": r.status,
            "created_at": r.created_at,
            "reviewed_at": r.reviewed_at,
        }
        for r in rows
    ]
