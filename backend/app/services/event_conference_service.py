"""
Conference service — multi-session events with parallel tracks.

A conference is a parent listing (`is_conference=True`). Sessions are
child events that carry `parent_event_id` and an optional `track_name`.
Two sessions with different track names may run in parallel; two
sessions in the same track must not overlap.

Sessions are never independently approved. They inherit the parent's
approval state: while the conference is pending, its sessions are
pending; when the conference publishes, its sessions publish with it.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventApproval,
    EventApprovalHistory,
    VALID_EVENT_TYPES,
)
from app.services.event_service import EventError, _now


logger = logging.getLogger(__name__)


class EventConferenceError(EventError):
    pass


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ============================================================================
# Conference
# ============================================================================

def mark_as_conference(db: Session, *, event_id: str) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventConferenceError("Event not found.", 404)
    event.is_conference = True
    db.commit()
    db.refresh(event)
    return event


def list_conferences(
    db: Session, *, limit: int = 100,
) -> list[Event]:
    return (
        db.query(Event)
        .filter(Event.is_conference.is_(True))
        .order_by(Event.starts_at.asc())
        .limit(limit)
        .all()
    )


# ============================================================================
# Sessions
# ============================================================================

def add_session(
    db: Session, *,
    conference_id: str,
    actor_id: str,
    data,
) -> Event:
    """
    Add a session to a conference. The session inherits the parent's
    listing type and scope, and its approval state.
    """
    conference = db.query(Event).filter(Event.id == conference_id).first()
    if not conference:
        raise EventConferenceError("Conference not found.", 404)
    if not conference.is_conference:
        raise EventConferenceError(
            "This event is not a conference; mark it as one first.", 400,
        )
    if conference.status in ("cancelled", "archived", "expired", "hidden"):
        raise EventConferenceError(
            f"Cannot add a session to a conference in status "
            f"'{conference.status}'.",
            409,
        )

    starts_at = _aware(data.starts_at)
    ends_at = getattr(data, "ends_at", None)
    if ends_at:
        ends_at = _aware(ends_at)
        if ends_at <= starts_at:
            raise EventConferenceError(
                "ends_at must be after starts_at.", 400,
            )

    track_name = getattr(data, "track_name", None)
    _assert_no_track_overlap(
        db,
        conference_id=conference_id,
        track_name=track_name,
        starts_at=starts_at,
        ends_at=ends_at or starts_at,
    )

    inherited_status = (
        "published" if conference.status == "published" else "pending_approval"
    )
    session = Event(
        publisher_id=conference.publisher_id,
        listing_type=conference.listing_type,
        event_type=getattr(data, "event_type", None) or conference.event_type,
        title=data.title,
        description=getattr(data, "description", None) or conference.description,
        starts_at=starts_at,
        ends_at=ends_at,
        location=getattr(data, "location", None),
        virtual_link=getattr(data, "virtual_link", None),
        source_type=None,
        source_id=None,
        scope_type=conference.scope_type,
        scope_ref_id=conference.scope_ref_id,
        status=inherited_status,
        published_at=conference.published_at,
        expires_at=conference.expires_at,
        max_participants=getattr(data, "max_participants", None),
        meeting_provider=getattr(data, "meeting_provider", None),
        meeting_id=getattr(data, "meeting_id", None),
        is_conference=False,
        parent_event_id=conference_id,
        track_name=track_name,
    )
    db.add(session)
    db.flush()

    db.add(EventApproval(
        event_id=session.id,
        submitter_id=actor_id,
        submitted_at=_now(),
        decision="approved" if inherited_status == "published" else None,
        reviewer_id=conference.publisher_id if inherited_status == "published" else None,
        reviewed_at=_now() if inherited_status == "published" else None,
        decision_reason="Session inherits the conference's approval.",
        resubmission_count=0,
    ))
    db.add(EventApprovalHistory(
        event_id=session.id,
        approval_id=None,
        actor_id=actor_id,
        from_status=None,
        to_status=inherited_status,
        reason=f"Conference session (track={track_name or 'main'}).",
    ))

    db.commit()
    db.refresh(session)
    logger.info(
        "[event.conference] session %s added to conference %s (track=%s)",
        session.id, conference_id, track_name,
    )
    return session


def _assert_no_track_overlap(
    db: Session, *,
    conference_id: str,
    track_name: str | None,
    starts_at: datetime,
    ends_at: datetime,
) -> None:
    q = (
        db.query(Event)
        .filter(
            Event.parent_event_id == conference_id,
            Event.status != "cancelled",
            Event.starts_at < ends_at,
        )
    )
    if track_name:
        q = q.filter(
            (Event.track_name == track_name) | (Event.track_name.is_(None))
        )
    for other in q.all():
        other_end = _aware(other.ends_at) if other.ends_at else _aware(
            other.starts_at,
        )
        if other_end > starts_at:
            raise EventConferenceError(
                f"Session overlaps another session in track "
                f"'{track_name or 'main'}' ({other.title}).",
                409,
            )


def publish_sessions(db: Session, *, conference: Event) -> int:
    """Publish every pending session when the conference publishes."""
    rows = (
        db.query(Event)
        .filter(
            Event.parent_event_id == conference.id,
            Event.status == "pending_approval",
        )
        .all()
    )
    for s in rows:
        s.status = "published"
        s.published_at = conference.published_at or _now()
        s.expires_at = conference.expires_at
        db.add(EventApprovalHistory(
            event_id=s.id,
            approval_id=None,
            actor_id=None,
            from_status="pending_approval",
            to_status="published",
            reason="Conference published.",
        ))
    if rows:
        db.commit()
    return len(rows)


def cancel_sessions(
    db: Session, *, conference: Event, reason: str,
) -> int:
    rows = (
        db.query(Event)
        .filter(
            Event.parent_event_id == conference.id,
            Event.status.notin_(("cancelled", "archived")),
        )
        .all()
    )
    for s in rows:
        prev = s.status
        s.status = "cancelled"
        s.cancellation_reason = reason
        db.add(EventApprovalHistory(
            event_id=s.id,
            approval_id=None,
            actor_id=None,
            from_status=prev,
            to_status="cancelled",
            reason=f"Conference cancelled: {reason}",
        ))
    if rows:
        db.commit()
    return len(rows)


def list_sessions(
    db: Session, *, conference_id: str,
) -> list[Event]:
    return (
        db.query(Event)
        .filter(Event.parent_event_id == conference_id)
        .order_by(Event.starts_at.asc())
        .all()
    )


def programme(db: Session, *, conference_id: str) -> dict:
    """
    The conference programme, grouped by track. Tracks are returned in
    first-session order; each session carries its time and status.
    """
    conference = db.query(Event).filter(Event.id == conference_id).first()
    if not conference:
        raise EventConferenceError("Conference not found.", 404)

    sessions = list_sessions(db, conference_id=conference_id)
    tracks: dict[str, list[dict]] = {}
    for s in sessions:
        key = s.track_name or "main"
        tracks.setdefault(key, []).append({
            "id": s.id,
            "title": s.title,
            "starts_at": s.starts_at,
            "ends_at": s.ends_at,
            "status": s.status,
            "location": s.location,
            "virtual_link": s.virtual_link,
        })

    return {
        "conference_id": conference.id,
        "title": conference.title,
        "starts_at": conference.starts_at,
        "ends_at": conference.ends_at,
        "status": conference.status,
        "tracks": [
            {"track_name": name, "sessions": items}
            for name, items in tracks.items()
        ],
        "session_count": len(sessions),
    }
