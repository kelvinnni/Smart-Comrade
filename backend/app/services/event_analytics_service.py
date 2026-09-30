"""
Event analytics — the organiser's view of what happened.

Analytics are retrospective: they describe attendance, engagement and
reach after the fact. Nothing here collects participant data ahead of
the session.

Metrics:
  attendance      classification counts, unique participants, average
                  and total watched time
  capacity        attendees against the declared maximum
  engagement      questions asked/answered/upvoted, polls, votes
  recordings      count and publication states
  notifications   lifecycle notifications logged per kind
"""
from __future__ import annotations

import logging

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventAttendance,
    EventPoll,
    EventPollVote,
    EventQuestion,
    EventQuestionUpvote,
    EventRecording,
)
from app.models.event_governance import EventNotificationLog


logger = logging.getLogger(__name__)


class EventAnalyticsError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def attendance_breakdown(db: Session, *, event_id: str) -> dict:
    rows = (
        db.query(
            EventAttendance.classification,
            func.count(EventAttendance.id),
            func.coalesce(func.sum(EventAttendance.total_duration_seconds), 0),
        )
        .filter(EventAttendance.event_id == event_id)
        .group_by(EventAttendance.classification)
        .all()
    )
    by_class = {r[0]: int(r[1]) for r in rows}
    total_seconds = sum(int(r[2]) for r in rows)
    unique = sum(by_class.values())
    attended = (
        by_class.get("full", 0)
        + by_class.get("partial", 0)
        + by_class.get("minimal", 0)
    )

    return {
        "unique_participants": unique,
        "attended": attended,
        "full": by_class.get("full", 0),
        "partial": by_class.get("partial", 0),
        "minimal": by_class.get("minimal", 0),
        "not_attended": by_class.get("not_attended", 0),
        "total_watch_seconds": total_seconds,
        "average_watch_seconds": (
            int(total_seconds / attended) if attended else 0
        ),
    }


def engagement_summary(db: Session, *, event_id: str) -> dict:
    questions = (
        db.query(func.count(EventQuestion.id))
        .filter(EventQuestion.event_id == event_id)
        .scalar()
    ) or 0
    answered = (
        db.query(func.count(EventQuestion.id))
        .filter(
            EventQuestion.event_id == event_id,
            EventQuestion.is_answered.is_(True),
        )
        .scalar()
    ) or 0
    upvotes = (
        db.query(func.count(EventQuestionUpvote.id))
        .join(
            EventQuestion,
            EventQuestionUpvote.question_id == EventQuestion.id,
        )
        .filter(EventQuestion.event_id == event_id)
        .scalar()
    ) or 0
    polls = (
        db.query(func.count(EventPoll.id))
        .filter(EventPoll.event_id == event_id)
        .scalar()
    ) or 0
    votes = (
        db.query(func.count(EventPollVote.id))
        .join(EventPoll, EventPollVote.poll_id == EventPoll.id)
        .filter(EventPoll.event_id == event_id)
        .scalar()
    ) or 0

    return {
        "questions_asked": int(questions),
        "questions_answered": int(answered),
        "question_upvotes": int(upvotes),
        "poll_count": int(polls),
        "poll_votes": int(votes),
    }


def recording_summary(db: Session, *, event_id: str) -> dict:
    rows = (
        db.query(EventRecording.publication, func.count(EventRecording.id))
        .filter(EventRecording.event_id == event_id)
        .group_by(EventRecording.publication)
        .all()
    )
    by_pub = {r[0]: int(r[1]) for r in rows}
    return {
        "total_recordings": sum(by_pub.values()),
        "private": by_pub.get("private", 0),
        "participants": by_pub.get("participants", 0),
        "public": by_pub.get("public", 0),
    }


def notification_summary(db: Session, *, event_id: str) -> dict:
    rows = (
        db.query(
            EventNotificationLog.notification_kind,
            func.count(EventNotificationLog.id),
        )
        .filter(EventNotificationLog.event_id == event_id)
        .group_by(EventNotificationLog.notification_kind)
        .all()
    )
    return {r[0]: int(r[1]) for r in rows}


def event_overview(db: Session, *, event_id: str) -> dict:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventAnalyticsError("Event not found.", 404)

    attendance = attendance_breakdown(db, event_id=event_id)
    capacity = event.max_participants

    return {
        "event_id": event.id,
        "title": event.title,
        "status": event.status,
        "listing_type": event.listing_type,
        "scope_type": event.scope_type,
        "starts_at": event.starts_at,
        "ends_at": event.ends_at,
        "capacity": capacity,
        "capacity_used_percent": (
            round(attendance["unique_participants"] / capacity * 100, 2)
            if capacity else None
        ),
        "attendance": attendance,
        "engagement": engagement_summary(db, event_id=event_id),
        "recordings": recording_summary(db, event_id=event_id),
        "notifications": notification_summary(db, event_id=event_id),
    }


def publisher_dashboard(
    db: Session, *, publisher_id: str, limit: int = 50,
) -> dict:
    events = (
        db.query(Event)
        .filter(Event.publisher_id == publisher_id)
        .order_by(Event.created_at.desc())
        .limit(limit)
        .all()
    )
    cards = []
    totals = {"events": len(events), "attendees": 0, "questions": 0}
    for e in events:
        att = attendance_breakdown(db, event_id=e.id)
        eng = engagement_summary(db, event_id=e.id)
        totals["attendees"] += att["unique_participants"]
        totals["questions"] += eng["questions_asked"]
        cards.append({
            "event_id": e.id,
            "title": e.title,
            "status": e.status,
            "starts_at": e.starts_at,
            "attendees": att["unique_participants"],
            "capacity": e.max_participants,
            "questions_asked": eng["questions_asked"],
        })
    return {"totals": totals, "events": cards}
