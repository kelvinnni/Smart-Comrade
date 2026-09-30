"""
Q&A service — questions, upvotes, answers.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventQuestion,
    EventQuestionUpvote,
)
from app.services.event_service import EventError


logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def submit_question(
    db: Session, *, event_id: str, author_id: str, body: str,
) -> EventQuestion:
    if not body or not body.strip():
        raise EventError("Question body cannot be empty.", 400)
    if len(body) > 2000:
        raise EventError("Question body exceeds 2000 characters.", 400)

    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventError("Event not found.", 404)
    if event.status != "published":
        raise EventError(
            "Questions may only be submitted to published events.", 409,
        )

    q = EventQuestion(event_id=event_id, author_id=author_id, body=body.strip())
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


def list_questions(
    db: Session, *, event_id: str,
    limit: int = 100, offset: int = 0,
    include_hidden: bool = False,
) -> list[EventQuestion]:
    q = db.query(EventQuestion).filter(EventQuestion.event_id == event_id)
    if not include_hidden:
        q = q.filter(EventQuestion.is_hidden.is_(False))
    return (
        q.order_by(
            EventQuestion.upvote_count.desc(),
            EventQuestion.created_at.asc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )


def upvote_question(
    db: Session, *, question_id: str, user_id: str,
) -> EventQuestion:
    question = (
        db.query(EventQuestion)
        .filter(EventQuestion.id == question_id)
        .first()
    )
    if not question:
        raise EventError("Question not found.", 404)

    existing = (
        db.query(EventQuestionUpvote)
        .filter(
            EventQuestionUpvote.question_id == question_id,
            EventQuestionUpvote.user_id == user_id,
        )
        .first()
    )
    if existing:
        raise EventError("You have already upvoted this question.", 409)

    db.add(EventQuestionUpvote(question_id=question_id, user_id=user_id))
    question.upvote_count += 1
    db.commit()
    db.refresh(question)
    return question


def answer_question(
    db: Session, *, question_id: str,
    answerer_id: str, answer_body: str,
) -> EventQuestion:
    question = (
        db.query(EventQuestion)
        .filter(EventQuestion.id == question_id)
        .first()
    )
    if not question:
        raise EventError("Question not found.", 404)
    if question.is_answered:
        raise EventError("Question is already answered.", 409)
    if not answer_body or not answer_body.strip():
        raise EventError("Answer body cannot be empty.", 400)

    question.is_answered = True
    question.answered_by_id = answerer_id
    question.answered_at = _now()
    question.answer_body = answer_body.strip()
    db.commit()
    db.refresh(question)

    try:
        event = db.query(Event).filter(Event.id == question.event_id).first()
        if event:
            from app.services import event_notification_service as notif_svc
            notif_svc.notify_question_answered(
                db, event=event, question_id=question.id,
                asker_id=question.author_id,
                answer_body=question.answer_body or "",
            )
    except Exception:
        logger.exception(
            "[event.qa] answer notification failed for %s", question.id,
        )
    return question


def hide_question(
    db: Session, *, question_id: str, actor_id: str,
) -> EventQuestion:
    question = (
        db.query(EventQuestion)
        .filter(EventQuestion.id == question_id)
        .first()
    )
    if not question:
        raise EventError("Question not found.", 404)
    question.is_hidden = True
    db.commit()
    db.refresh(question)
    return question