"""
Event service — Events module.

Handles event CRUD, listing, and expiry.

Event is a listing with optional capacity.

Free events:
  - must be institution-scoped
  - approved → published immediately
  - expires_at = published_at + 30 days

Paid events:
  - scope can be institution | county | national
  - approved → published
  - stays live while the associated EventAdvertisement is active
  - on ad lapse: status → hidden, hidden_until = now + 14 days
  - after grace: status → archived (soft)
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventApproval,
    EventApprovalHistory,
    VALID_LISTING_TYPES,
    VALID_EVENT_TYPES,
    VALID_SCOPE_TYPES,
    VALID_SOURCE_TYPES,
    VALID_MEETING_PROVIDERS,
)


logger = logging.getLogger(__name__)


FREE_LISTING_EXPIRY_DAYS = 30
PAID_GRACE_PERIOD_DAYS = 14


class EventError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


_SCOPE_MODEL = {
    "group": ("app.models.group", "Group"),
    "school": ("app.models.academic", "School"),
    "institution": ("app.models.academic", "Institution"),
    "county": ("app.models.academic", "County"),
    "regional": ("app.models.academic", "Region"),
}


def _validate_scope_ref(
    db: Session, scope_type: str, scope_ref_id: str | None,
) -> None:
    """
    Confirm the scope ref points at a real entity of the right kind.
    Covers the six scope levels: group, school, institution, county,
    regional, national.
    """
    if scope_type == "national":
        return
    target = _SCOPE_MODEL.get(scope_type)
    if not target:
        raise EventError(f"Invalid scope_type '{scope_type}'.", 400)
    module_name, class_name = target
    import importlib

    model = getattr(importlib.import_module(module_name), class_name)
    exists = (
        db.query(model.id).filter(model.id == scope_ref_id).first()
    )
    if not exists:
        raise EventError(
            f"No {scope_type} found for scope_ref_id '{scope_ref_id}'.", 404,
        )


# ============================================================================
# Create
# ============================================================================

def create_event(
    db: Session, *, publisher_id: str, data,
) -> Event:
    if data.listing_type not in VALID_LISTING_TYPES:
        raise EventError(f"Invalid listing_type '{data.listing_type}'.", 400)
    if data.event_type not in VALID_EVENT_TYPES:
        raise EventError(f"Invalid event_type '{data.event_type}'.", 400)
    if data.scope_type not in VALID_SCOPE_TYPES:
        raise EventError(f"Invalid scope_type '{data.scope_type}'.", 400)

    if data.listing_type == "free" and data.scope_type != "institution":
        raise EventError(
            "Free events must be institution-scoped. "
            "Publishing to county or national requires a paid event.", 400,
        )

    if data.scope_type == "national" and data.scope_ref_id:
        raise EventError(
            "scope_ref_id must be NULL for national scope.", 400,
        )
    if data.scope_type != "national" and not data.scope_ref_id:
        raise EventError(
            f"scope_ref_id is required for scope_type '{data.scope_type}'.", 400,
        )
    if data.scope_type == "national":
        _validate_scope_ref(db, "national", None)
    elif data.scope_ref_id:
        _validate_scope_ref(db, data.scope_type, data.scope_ref_id)

    if (data.source_type and not data.source_id) or (
        data.source_id and not data.source_type
    ):
        raise EventError(
            "source_type and source_id must be provided together.", 400,
        )

    if data.source_type and data.source_type not in VALID_SOURCE_TYPES:
        raise EventError(
            f"Invalid source_type '{data.source_type}'.", 400,
        )

    if data.ends_at and data.ends_at <= data.starts_at:
        raise EventError("ends_at must be after starts_at.", 400)

    if (
        data.meeting_provider
        and data.meeting_provider not in VALID_MEETING_PROVIDERS
    ):
        raise EventError(
            f"Invalid meeting_provider '{data.meeting_provider}'.", 400,
        )

    if data.max_participants is not None and data.max_participants <= 0:
        raise EventError("max_participants must be greater than zero.", 400)

    if data.source_type == "forum" and data.source_id:
        from app.models.forum import Forum
        forum = db.query(Forum).filter(Forum.id == data.source_id).first()
        if not forum:
            raise EventError("Referenced forum not found.", 404)

    event = Event(
        publisher_id=publisher_id,
        listing_type=data.listing_type,
        event_type=data.event_type,
        title=data.title,
        description=data.description,
        starts_at=data.starts_at,
        ends_at=data.ends_at,
        location=data.location,
        virtual_link=data.virtual_link,
        source_type=data.source_type,
        source_id=data.source_id,
        scope_type=data.scope_type,
        scope_ref_id=data.scope_ref_id,
        status="pending_approval",
        max_participants=data.max_participants,
        meeting_provider=data.meeting_provider,
        meeting_id=data.meeting_id,
    )
    db.add(event)
    db.flush()

    submission = EventApproval(
        event_id=event.id,
        submitter_id=publisher_id,
        submitted_at=_now(),
        resubmission_count=0,
    )
    db.add(submission)
    db.flush()

    db.add(EventApprovalHistory(
        event_id=event.id,
        approval_id=submission.id,
        actor_id=publisher_id,
        from_status=None,
        to_status="pending_approval",
        reason="Initial submission",
    ))

    db.commit()
    db.refresh(event)

    # National events are approved independently by each region.
    if event.scope_type == "national":
        try:
            from app.services import event_approval_service as appr_svc
            appr_svc.init_region_approvals(db, event=event)
        except Exception:
            logger.exception(
                "[event] region approval init failed for %s", event.id,
            )

    return event


# ============================================================================
# Update
# ============================================================================

def update_event(
    db: Session, *, event_id: str, actor_id: str, data,
) -> Event:
    event = get_event(db, event_id)

    if event.publisher_id != actor_id:
        raise EventError("Only the publisher may edit this event.", 403)

    if event.status in ("expired", "archived", "cancelled"):
        raise EventError(
            f"Cannot edit an event in status '{event.status}'.", 409,
        )

    update_data = data.model_dump(exclude_unset=True)

    if "meeting_provider" in update_data and update_data["meeting_provider"]:
        if update_data["meeting_provider"] not in VALID_MEETING_PROVIDERS:
            raise EventError(
                f"Invalid meeting_provider "
                f"'{update_data['meeting_provider']}'.", 400,
            )

    if "max_participants" in update_data and update_data["max_participants"] is not None:
        if update_data["max_participants"] <= 0:
            raise EventError(
                "max_participants must be greater than zero.", 400,
            )

    for field, value in update_data.items():
        if value is not None:
            setattr(event, field, value)

    if event.ends_at and event.ends_at <= event.starts_at:
        raise EventError("ends_at must be after starts_at.", 400)

    db.commit()
    db.refresh(event)

    if event.status == "published":
        try:
            from app.services import event_notification_service as notif_svc
            notif_svc.notify_event_changed(
                db, event,
                "Details have been updated; check the listing for the "
                "current schedule and venue.",
            )
        except Exception:
            logger.exception(
                "[event] change notification failed for %s", event.id,
            )

    return event


# ============================================================================
# Cancel
# ============================================================================

def cancel_event(
    db: Session, *, event_id: str, actor_id: str, reason: str,
) -> Event:
    event = get_event(db, event_id)
    if event.publisher_id != actor_id:
        raise EventError("Only the publisher may cancel this event.", 403)
    if event.status in ("expired", "archived", "cancelled"):
        raise EventError(
            f"Event is already in a terminal state ({event.status}).", 409,
        )

    prev = event.status
    event.status = "cancelled"
    event.cancellation_reason = reason

    db.add(EventApprovalHistory(
        event_id=event.id,
        approval_id=None,
        actor_id=actor_id,
        from_status=prev,
        to_status="cancelled",
        reason=reason,
    ))

    db.commit()
    db.refresh(event)

    try:
        from app.services import event_notification_service as notif_svc
        notif_svc.notify_event_cancelled(db, event, reason)
        from app.services import event_reminder_service as rem_svc
        rem_svc.cancel_event_reminders(
            db, event_id=event.id, reason="event_cancelled",
        )
        if event.is_conference:
            from app.services import event_conference_service as conf_svc
            conf_svc.cancel_sessions(db, conference=event, reason=reason)
    except Exception:
        logger.exception(
            "[event] cancellation fan-out failed for %s", event.id,
        )

    return event


# ============================================================================
# Read
# ============================================================================

def get_event(db: Session, event_id: str) -> Event:
    e = db.query(Event).filter(Event.id == event_id).first()
    if not e:
        raise EventError("Event not found.", 404)
    return e


def list_events(
    db: Session, *,
    scope_type: str | None = None,
    scope_ref_id: str | None = None,
    event_type: str | None = None,
    listing_type: str | None = None,
    include_past: bool = False,
    limit: int = 50,
    cursor: str | None = None,
) -> dict:
    q = db.query(Event).filter(Event.status == "published")

    if scope_type:
        q = q.filter(Event.scope_type == scope_type)
    if scope_ref_id:
        q = q.filter(Event.scope_ref_id == scope_ref_id)
    if event_type:
        q = q.filter(Event.event_type == event_type)
    if listing_type:
        q = q.filter(Event.listing_type == listing_type)

    if not include_past:
        q = q.filter(Event.starts_at >= _now())

    if cursor:
        try:
            cursor_dt = datetime.fromisoformat(cursor)
            q = q.filter(Event.starts_at > cursor_dt)
        except ValueError:
            raise EventError("Invalid cursor.", 400)

    rows = q.order_by(Event.starts_at.asc()).limit(limit + 1).all()
    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = (
        rows[-1].starts_at.isoformat() if rows and has_more else None
    )
    return {
        "events": rows,
        "next_cursor": next_cursor,
        "has_more": has_more,
    }


def list_my_events(
    db: Session, *, publisher_id: str,
    limit: int = 50,
    cursor: str | None = None,
) -> dict:
    q = db.query(Event).filter(Event.publisher_id == publisher_id)
    if cursor:
        try:
            cursor_dt = datetime.fromisoformat(cursor)
            q = q.filter(Event.created_at < cursor_dt)
        except ValueError:
            raise EventError("Invalid cursor.", 400)

    rows = q.order_by(Event.created_at.desc()).limit(limit + 1).all()
    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = (
        rows[-1].created_at.isoformat() if rows and has_more else None
    )
    return {
        "events": rows,
        "next_cursor": next_cursor,
        "has_more": has_more,
    }


# ============================================================================
# Paid-event lifecycle hooks
# ============================================================================

def hide_paid_event_on_ad_lapse(db: Session, *, event_id: str) -> Event:
    event = get_event(db, event_id)
    if event.listing_type != "paid":
        raise EventError(
            "Only paid events can be hidden by ad lapse.", 400,
        )
    if event.status != "published":
        return event

    prev = event.status
    event.status = "hidden"
    event.hidden_until = _now() + timedelta(days=PAID_GRACE_PERIOD_DAYS)

    db.add(EventApprovalHistory(
        event_id=event.id,
        approval_id=None,
        actor_id=None,
        from_status=prev,
        to_status="hidden",
        reason="EventAdvertisement expired — 2-week grace period.",
    ))

    db.commit()
    db.refresh(event)
    return event


def unhide_paid_event_on_renewal(db: Session, *, event_id: str) -> Event:
    event = get_event(db, event_id)
    if event.status != "hidden":
        return event

    prev = event.status
    event.status = "published"
    event.hidden_until = None

    db.add(EventApprovalHistory(
        event_id=event.id,
        approval_id=None,
        actor_id=None,
        from_status=prev,
        to_status="published",
        reason="Ad renewed — listing reactivated.",
    ))

    db.commit()
    db.refresh(event)
    return event


# ============================================================================
# Expiry sweep
# ============================================================================

def expire_stale_events(db: Session, *, batch_size: int = 200) -> int:
    now = _now()

    free_to_expire = db.query(Event).filter(
        Event.status == "published",
        Event.listing_type == "free",
        Event.expires_at.isnot(None),
        Event.expires_at <= now,
    ).limit(batch_size).all()

    for e in free_to_expire:
        prev = e.status
        e.status = "expired"
        db.add(EventApprovalHistory(
            event_id=e.id,
            approval_id=None,
            actor_id=None,
            from_status=prev,
            to_status="expired",
            reason="Free listing expired (30 days).",
        ))

    paid_to_archive = db.query(Event).filter(
        Event.status == "hidden",
        Event.listing_type == "paid",
        Event.hidden_until.isnot(None),
        Event.hidden_until <= now,
    ).limit(batch_size).all()

    for e in paid_to_archive:
        prev = e.status
        e.status = "archived"
        db.add(EventApprovalHistory(
            event_id=e.id,
            approval_id=None,
            actor_id=None,
            from_status=prev,
            to_status="archived",
            reason="Ad lapse grace period ended — soft-archived.",
        ))

    if free_to_expire or paid_to_archive:
        db.commit()

    return len(free_to_expire) + len(paid_to_archive)