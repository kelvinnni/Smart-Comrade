"""
Event approval service — Events module.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventApproval,
    EventApprovalHistory,
)
from app.services.event_service import EventError


logger = logging.getLogger(__name__)


FREE_LISTING_EXPIRY_DAYS = 30


class EventApprovalError(EventError):
    """Raised by approval-related operations."""
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


_SCOPE_ALLOWED_ROLES = {
    # group + school are institution-level decisions
    "group": {
        "group_leader", "institution_admin", "county_admin",
        "regional_admin", "super_admin",
    },
    "school": {
        "institution_admin", "county_admin", "regional_admin", "super_admin",
    },
    "institution": {
        "institution_admin", "county_admin", "regional_admin", "super_admin",
    },
    "county": {
        "county_admin", "regional_admin", "super_admin",
    },
    "regional": {
        "regional_admin", "super_admin",
    },
    "national": {
        "regional_admin", "super_admin",
    },
}

# Scopes that are decided as a single approval row.
_SINGLE_DECISION_SCOPES = (
    "group", "school", "institution", "county", "regional",
)


def _resolve_roles(db: Session, user_id: str) -> set[str]:
    from app.services.role_service import resolve_user_permissions
    roles, _ = resolve_user_permissions(db, user_id)
    return set(roles or [])


def _can_approve(db: Session, approver_id: str, event: Event) -> bool:
    roles = _resolve_roles(db, approver_id)
    allowed = _SCOPE_ALLOWED_ROLES.get(event.scope_type, set())
    return bool(roles & allowed)


def _validate_for_approval(event: Event) -> None:
    if event.listing_type == "free":
        if event.scope_type != "institution":
            raise EventApprovalError(
                "Free events must be institution-scoped. "
                "Only paid events can reach county or national scope.",
                400,
            )
        if event.starts_at <= _now():
            raise EventApprovalError(
                "Cannot approve an event whose starts_at is in the past.",
                400,
            )

    if event.scope_type == "national" and event.scope_ref_id:
        raise EventApprovalError(
            "National events must have a NULL scope_ref_id.", 400,
        )
    if event.scope_type != "national" and not event.scope_ref_id:
        raise EventApprovalError(
            f"scope_ref_id is required for scope_type '{event.scope_type}'.",
            400,
        )


def get_current_approval(db: Session, *, event_id: str) -> EventApproval:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventApprovalError("Event not found.", 404)

    approval = (
        db.query(EventApproval)
        .filter(EventApproval.event_id == event_id)
        .order_by(EventApproval.submitted_at.desc())
        .first()
    )
    if not approval:
        raise EventApprovalError(
            "No approval record exists for this event.", 404,
        )
    return approval


def list_history(
    db: Session, *,
    event_id: str,
    limit: int = 200,
    cursor: str | None = None,
) -> dict:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventApprovalError("Event not found.", 404)

    q = db.query(EventApprovalHistory).filter(
        EventApprovalHistory.event_id == event_id,
    )

    if cursor:
        try:
            cursor_dt = datetime.fromisoformat(cursor)
            q = q.filter(EventApprovalHistory.created_at > cursor_dt)
        except ValueError:
            raise EventApprovalError("Invalid cursor.", 400)

    rows = (
        q.order_by(EventApprovalHistory.created_at.asc())
        .limit(limit + 1)
        .all()
    )
    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = (
        rows[-1].created_at.isoformat() if rows and has_more else None
    )
    return {
        "history": rows,
        "next_cursor": next_cursor,
        "has_more": has_more,
    }


def list_pending_for_approver(
    db: Session, *,
    approver_id: str,
    limit: int = 50,
    cursor: str | None = None,
) -> dict:
    roles = _resolve_roles(db, approver_id)

    all_scopes = [
        "group", "school", "institution", "county", "regional",
        "national",
    ]
    allowed_scopes: list[str]
    if "super_admin" in roles:
        allowed_scopes = all_scopes
    elif "regional_admin" in roles:
        allowed_scopes = ["county", "regional", "national"]
    elif "county_admin" in roles:
        allowed_scopes = ["group", "school", "institution", "county"]
    elif "institution_admin" in roles:
        allowed_scopes = ["group", "school", "institution"]
    elif "group_leader" in roles:
        allowed_scopes = ["group"]
    else:
        allowed_scopes = []

    if not allowed_scopes:
        return {"approvals": [], "next_cursor": None, "has_more": False}

    q = (
        db.query(EventApproval, Event)
        .join(Event, EventApproval.event_id == Event.id)
        .filter(
            EventApproval.decision.is_(None),
            Event.status == "pending_approval",
            Event.scope_type.in_(allowed_scopes),
        )
    )

    if cursor:
        try:
            cursor_dt = datetime.fromisoformat(cursor)
            q = q.filter(EventApproval.submitted_at > cursor_dt)
        except ValueError:
            raise EventApprovalError("Invalid cursor.", 400)

    rows = (
        q.order_by(EventApproval.submitted_at.asc())
        .limit(limit + 1)
        .all()
    )
    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = (
        rows[-1][0].submitted_at.isoformat() if rows and has_more else None
    )
    return {
        "approvals": rows,
        "next_cursor": next_cursor,
        "has_more": has_more,
    }


def decide_approval(
    db: Session, *,
    event_id: str,
    approver_id: str,
    approve: bool,
    reason: str | None = None,
) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventApprovalError("Event not found.", 404)

    if event.scope_type == "national":
        raise EventApprovalError(
            "National events are approved independently by each region. "
            "Use the region approval endpoint.",
            409,
        )

    if event.status != "pending_approval":
        raise EventApprovalError(
            f"Event is not pending approval (current status: {event.status}).",
            409,
        )

    approval = (
        db.query(EventApproval)
        .filter(
            EventApproval.event_id == event_id,
            EventApproval.decision.is_(None),
        )
        .order_by(EventApproval.submitted_at.desc())
        .first()
    )
    if not approval:
        raise EventApprovalError(
            "No pending approval found for this event.", 404,
        )

    if not _can_approve(db, approver_id, event):
        raise EventApprovalError(
            "You do not have authority to approve this event.", 403,
        )

    prev_status = event.status
    now = _now()

    if approve:
        _validate_for_approval(event)

        event.status = "published"
        event.published_at = now
        if event.listing_type == "free":
            event.expires_at = now + timedelta(days=FREE_LISTING_EXPIRY_DAYS)
        else:
            event.expires_at = None

        approval.decision = "approved"
        approval.decision_reason = reason
        approval.reviewer_id = approver_id
        approval.reviewed_at = now

        db.add(EventApprovalHistory(
            event_id=event.id,
            approval_id=approval.id,
            actor_id=approver_id,
            from_status=prev_status,
            to_status="published",
            reason=reason or "Approved.",
        ))
        logger.info(
            "Event %s approved by %s (scope=%s).",
            event.id, approver_id, event.scope_type,
        )

    else:
        if not reason or not reason.strip():
            raise EventApprovalError(
                "A rejection reason is required.", 400,
            )

        event.status = "rejected"
        approval.decision = "rejected"
        approval.decision_reason = reason
        approval.reviewer_id = approver_id
        approval.reviewed_at = now

        db.add(EventApprovalHistory(
            event_id=event.id,
            approval_id=approval.id,
            actor_id=approver_id,
            from_status=prev_status,
            to_status="rejected",
            reason=reason,
        ))
        logger.info(
            "Event %s rejected by %s.", event.id, approver_id,
        )

    db.commit()
    db.refresh(event)

    if event.status == "published":
        try:
            from app.services import event_notification_service as notif_svc
            notif_svc.notify_event_approved(db, event)
            notif_svc.notify_event_published(db, event)
        except Exception:
            logger.exception(
                "[event.approval] publish notification failed for %s",
                event.id,
            )
        if event.is_conference:
            try:
                from app.services import event_conference_service as conf_svc
                conf_svc.publish_sessions(db, conference=event)
            except Exception:
                logger.exception(
                    "[event.approval] session publish failed for %s", event.id,
                )
    elif event.status == "rejected":
        _notify_approval(db, event, approved=False, reason=reason)

    return event


def withdraw_submission(
    db: Session, *, event_id: str, actor_id: str,
) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventApprovalError("Event not found.", 404)

    if event.publisher_id != actor_id:
        raise EventApprovalError(
            "Only the publisher may withdraw the submission.", 403,
        )

    if event.status != "pending_approval":
        raise EventApprovalError(
            f"Cannot withdraw an event in status '{event.status}'.", 409,
        )

    approval = (
        db.query(EventApproval)
        .filter(
            EventApproval.event_id == event_id,
            EventApproval.decision.is_(None),
        )
        .order_by(EventApproval.submitted_at.desc())
        .first()
    )
    if not approval:
        raise EventApprovalError(
            "No pending approval to withdraw.", 404,
        )

    prev_status = event.status
    now = _now()

    event.status = "cancelled"
    event.cancellation_reason = "Withdrawn by publisher before review."

    approval.decision = "withdrawn"
    approval.decision_reason = "Withdrawn by publisher before review."
    approval.reviewer_id = actor_id
    approval.reviewed_at = now

    db.add(EventApprovalHistory(
        event_id=event.id,
        approval_id=approval.id,
        actor_id=actor_id,
        from_status=prev_status,
        to_status="cancelled",
        reason="Submission withdrawn by publisher.",
    ))

    db.commit()
    db.refresh(event)
    return event


def resubmit(
    db: Session, *, event_id: str, actor_id: str,
) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventApprovalError("Event not found.", 404)

    if event.publisher_id != actor_id:
        raise EventApprovalError(
            "Only the publisher may resubmit this event.", 403,
        )

    if event.status != "rejected":
        raise EventApprovalError(
            f"Only rejected events can be resubmitted "
            f"(current status: {event.status}).",
            409,
        )

    previous_attempts = (
        db.query(EventApproval)
        .filter(EventApproval.event_id == event_id)
        .count()
    )

    now = _now()
    new_approval = EventApproval(
        event_id=event.id,
        submitter_id=actor_id,
        submitted_at=now,
        resubmission_count=previous_attempts,
    )
    db.add(new_approval)
    db.flush()

    prev_status = event.status
    event.status = "pending_approval"

    db.add(EventApprovalHistory(
        event_id=event.id,
        approval_id=new_approval.id,
        actor_id=actor_id,
        from_status=prev_status,
        to_status="pending_approval",
        reason=f"Resubmission (attempt #{previous_attempts + 1}).",
    ))

    db.commit()
    db.refresh(event)
    logger.info(
        "Event %s resubmitted by %s (attempt #%d).",
        event.id, actor_id, previous_attempts + 1,
    )
    if event.scope_type == "national":
        init_region_approvals(db, event=event)
    return event


# ============================================================================
# Per-region national approval
# ============================================================================
# A national event is approved independently by each region. A rejection
# in one region does not block another; the event publishes to the
# regions that approved and stays invisible to those that did not.

def init_region_approvals(db: Session, *, event: Event) -> int:
    """Create a pending approval row per region for a national event."""
    from app.models.academic import Region
    from app.models.event_governance import EventNationalRegionApproval

    if event.scope_type != "national":
        return 0

    existing = {
        r.region_id for r in (
            db.query(EventNationalRegionApproval)
            .filter(EventNationalRegionApproval.event_id == event.id)
            .all()
        )
    }
    created = 0
    for region in db.query(Region).all():
        if region.id in existing:
            continue
        db.add(EventNationalRegionApproval(
            event_id=event.id,
            region_id=region.id,
            decision="pending",
        ))
        created += 1
    if created:
        db.commit()
    return created


def list_region_approvals(
    db: Session, *, event_id: str,
) -> list:
    from app.models.event_governance import EventNationalRegionApproval

    return (
        db.query(EventNationalRegionApproval)
        .filter(EventNationalRegionApproval.event_id == event_id)
        .order_by(EventNationalRegionApproval.created_at.asc())
        .all()
    )


def _can_approve_region(
    db: Session, *, approver_id: str, region_id: str,
) -> bool:
    roles = _resolve_roles(db, approver_id)
    if "super_admin" in roles:
        return True
    return "regional_admin" in roles


def decide_region_approval(
    db: Session, *,
    event_id: str,
    region_id: str,
    approver_id: str,
    approve: bool,
    reason: str | None = None,
) -> Event:
    """
    Record one region's decision. Publication is regional: the event
    becomes visible the moment the first region approves, and stays
    hidden from regions that rejected or have not decided.
    """
    from app.models.event_governance import EventNationalRegionApproval

    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventApprovalError("Event not found.", 404)
    if event.scope_type != "national":
        raise EventApprovalError(
            "Region approval applies to national events only.", 400,
        )
    if event.status in ("cancelled", "archived", "expired"):
        raise EventApprovalError(
            f"Cannot review an event in status '{event.status}'.", 409,
        )
    if not _can_approve_region(db, approver_id=approver_id, region_id=region_id):
        raise EventApprovalError(
            "You do not have authority to approve for this region.", 403,
        )

    row = (
        db.query(EventNationalRegionApproval)
        .filter(
            EventNationalRegionApproval.event_id == event_id,
            EventNationalRegionApproval.region_id == region_id,
        )
        .first()
    )
    if not row:
        raise EventApprovalError(
            "No region approval row exists for this region.", 404,
        )
    if row.decision != "pending":
        raise EventApprovalError(
            f"Region has already decided ({row.decision}).", 409,
        )

    now = _now()
    row.reviewer_id = approver_id
    row.reviewed_at = now
    row.reason = reason

    if approve:
        _validate_for_approval(event)
        row.decision = "approved"

        # The overall approval row is marked approved on first regional
        # approval; the event publishes immediately.
        overall = (
            db.query(EventApproval)
            .filter(
                EventApproval.event_id == event_id,
                EventApproval.decision.is_(None),
            )
            .order_by(EventApproval.submitted_at.desc())
            .first()
        )
        prev_status = event.status
        if overall:
            overall.decision = "approved"
            overall.decision_reason = reason or "Approved by region."
            overall.reviewer_id = approver_id
            overall.reviewed_at = now

        if event.status != "published":
            event.status = "published"
            event.published_at = now
            event.expires_at = (
                now + timedelta(days=FREE_LISTING_EXPIRY_DAYS)
                if event.listing_type == "free" else None
            )
            db.add(EventApprovalHistory(
                event_id=event.id,
                approval_id=overall.id if overall else None,
                actor_id=approver_id,
                from_status=prev_status,
                to_status="published",
                reason=reason or f"Approved by region {region_id}.",
            ))

        # Publish any child conference sessions with the parent.
        if event.is_conference:
            from app.services import event_conference_service as conf_svc
            try:
                conf_svc.publish_sessions(db, conference=event)
            except Exception:
                logger.exception(
                    "[event.approval] session publish failed for %s", event.id,
                )
        db.commit()
        db.refresh(event)
        _notify_approval(db, event, approved=True, reason=reason)
        logger.info(
            "National event %s approved for region %s by %s.",
            event.id, region_id, approver_id,
        )
        return event

    # Rejection for this region only.
    if not reason or not reason.strip():
        raise EventApprovalError("A rejection reason is required.", 400)
    row.decision = "rejected"

    remaining = (
        db.query(EventNationalRegionApproval)
        .filter(
            EventNationalRegionApproval.event_id == event_id,
            EventNationalRegionApproval.decision == "pending",
        )
        .count()
    )
    approved_any = (
        db.query(EventNationalRegionApproval)
        .filter(
            EventNationalRegionApproval.event_id == event_id,
            EventNationalRegionApproval.decision == "approved",
        )
        .count()
        or event.status == "published"
    )

    if not approved_any and remaining == 0:
        prev_status = event.status
        event.status = "rejected"
        overall = (
            db.query(EventApproval)
            .filter(
                EventApproval.event_id == event_id,
                EventApproval.decision.is_(None),
            )
            .order_by(EventApproval.submitted_at.desc())
            .first()
        )
        if overall:
            overall.decision = "rejected"
            overall.decision_reason = reason
            overall.reviewer_id = approver_id
            overall.reviewed_at = now
        db.add(EventApprovalHistory(
            event_id=event.id,
            approval_id=overall.id if overall else None,
            actor_id=approver_id,
            from_status=prev_status,
            to_status="rejected",
            reason=reason,
        ))
        db.commit()
        db.refresh(event)
        _notify_approval(db, event, approved=False, reason=reason)
        return event

    db.commit()
    db.refresh(event)
    logger.info(
        "National event %s rejected for region %s (partial).",
        event.id, region_id,
    )
    return event


def _notify_approval(
    db: Session, event: Event, *, approved: bool, reason: str | None,
) -> None:
    try:
        from app.services import event_notification_service as notif_svc
        if approved:
            notif_svc.notify_event_approved(db, event)
        else:
            notif_svc.notify_event_rejected(db, event, reason or "Rejected.")
    except Exception:
        logger.exception(
            "[event.approval] publisher notification failed for %s", event.id,
        )


def region_decisions_summary(db: Session, *, event_id: str) -> dict:
    rows = list_region_approvals(db, event_id=event_id)
    counts = {"pending": 0, "approved": 0, "rejected": 0}
    for r in rows:
        counts[r.decision] = counts.get(r.decision, 0) + 1
    return {
        "total_regions": len(rows),
        "pending": counts["pending"],
        "approved": counts["approved"],
        "rejected": counts["rejected"],
        "visible_region_ids": [
            r.region_id for r in rows if r.decision == "approved"
        ],
    }