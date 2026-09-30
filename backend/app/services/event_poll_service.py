"""
Poll service — creation, voting, results.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventPoll,
    EventPollOption,
    EventPollVote,
)
from app.services.event_service import EventError


logger = logging.getLogger(__name__)

MAX_OPTIONS = 20


def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_poll(
    db: Session, *, event_id: str, creator_id: str,
    question: str, options: list[str], is_anonymous: bool = False,
) -> EventPoll:
    if not question or not question.strip():
        raise EventError("Poll question cannot be empty.", 400)
    if not options or len(options) < 2:
        raise EventError("A poll requires at least 2 options.", 400)
    if len(options) > MAX_OPTIONS:
        raise EventError(
            f"A poll may have at most {MAX_OPTIONS} options.", 400,
        )
    for opt in options:
        if not opt or not opt.strip():
            raise EventError("Poll options cannot be empty.", 400)

    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventError("Event not found.", 404)

    poll = EventPoll(
        event_id=event_id,
        creator_id=creator_id,
        question=question.strip(),
        is_anonymous=is_anonymous,
        status="open",
    )
    db.add(poll)
    db.flush()

    for idx, label in enumerate(options):
        db.add(EventPollOption(
            poll_id=poll.id, label=label.strip(), order_index=idx,
        ))

    db.commit()
    db.refresh(poll)

    try:
        from app.services import event_notification_service as notif_svc
        notif_svc.notify_poll_opened(
            db, event=event, poll_id=poll.id, question=poll.question,
        )
    except Exception:
        logger.exception(
            "[event.poll] open notification failed for %s", poll.id,
        )
    return poll


def list_polls(db: Session, *, event_id: str) -> list[EventPoll]:
    return (
        db.query(EventPoll)
        .filter(EventPoll.event_id == event_id)
        .order_by(EventPoll.created_at.desc())
        .all()
    )


def vote(
    db: Session, *, poll_id: str, option_id: str, user_id: str,
) -> EventPoll:
    poll = db.query(EventPoll).filter(EventPoll.id == poll_id).first()
    if not poll:
        raise EventError("Poll not found.", 404)
    if poll.status != "open":
        raise EventError("Poll is closed.", 409)

    option = (
        db.query(EventPollOption)
        .filter(
            EventPollOption.id == option_id,
            EventPollOption.poll_id == poll_id,
        )
        .first()
    )
    if not option:
        raise EventError("Option does not belong to this poll.", 400)

    existing = (
        db.query(EventPollVote)
        .filter(
            EventPollVote.poll_id == poll_id,
            EventPollVote.user_id == user_id,
        )
        .first()
    )
    if existing:
        raise EventError("You have already voted in this poll.", 409)

    db.add(EventPollVote(
        poll_id=poll_id, option_id=option_id, user_id=user_id,
    ))
    db.commit()
    db.refresh(poll)
    return poll


def close_poll(db: Session, *, poll_id: str) -> EventPoll:
    poll = db.query(EventPoll).filter(EventPoll.id == poll_id).first()
    if not poll:
        raise EventError("Poll not found.", 404)
    if poll.status == "closed":
        return poll
    poll.status = "closed"
    poll.closed_at = _now()
    db.commit()
    db.refresh(poll)

    try:
        event = db.query(Event).filter(Event.id == poll.event_id).first()
        if event:
            from app.services import event_notification_service as notif_svc
            notif_svc.notify_poll_results(
                db, event=event, poll_id=poll.id, question=poll.question,
            )
    except Exception:
        logger.exception(
            "[event.poll] results notification failed for %s", poll.id,
        )
    return poll


def get_results(db: Session, *, poll_id: str) -> dict:
    poll = db.query(EventPoll).filter(EventPoll.id == poll_id).first()
    if not poll:
        raise EventError("Poll not found.", 404)

    counts = dict(
        db.query(EventPollVote.option_id, func.count(EventPollVote.id))
        .filter(EventPollVote.poll_id == poll_id)
        .group_by(EventPollVote.option_id)
        .all()
    )
    total = sum(counts.values())
    options = []
    for opt in sorted(poll.options, key=lambda o: o.order_index):
        c = counts.get(opt.id, 0)
        options.append({
            "option_id": opt.id,
            "label": opt.label,
            "votes": c,
            "percentage": (c / total * 100.0) if total else 0.0,
        })
    return {
        "poll_id": poll.id,
        "question": poll.question,
        "status": poll.status,
        "is_anonymous": poll.is_anonymous,
        "total_votes": total,
        "options": options,
    }