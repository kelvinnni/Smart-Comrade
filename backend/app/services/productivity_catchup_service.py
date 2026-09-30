"""
Module 010 — missed-class catch-up flow.

Mark missed class → record a topic overview → discover platform resources
(unit materials, Unit Rep resources, question bank) → optionally generate
an AI summary (paid) → auto-generate a catch-up task due within the same
academic week.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.academic import Unit, UnitMembership
from app.models.productivity import MissedClassCatchUp, ProductivityTask
from app.services import ai_allowance_service as allowance
from app.services import ai_assistance_service as ai
from app.services import access_gate_service as gate
from app.services import productivity_notification_service as notify
from app.services import productivity_service as prod
from app.services.productivity_service import ProductivityError

MAX_AI_CANDIDATES = 12


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Missed Class Service
# ============================================================================

def mark_class_missed(
    db: Session, *, user_id: str, topic_overview: str,
    event_class_id: str | None = None, unit_id: str | None = None,
    class_title: str | None = None, class_date: datetime | None = None,
) -> MissedClassCatchUp:
    # Gate on write, but never require a reason for missing class.
    try:
        gate.ensure_can_write(db, user_id, surface="catch-up")
    except gate.AccessGateError as exc:
        raise ProductivityError(exc.message, exc.status_code)

    if not topic_overview or len(topic_overview.strip()) < 5:
        raise ProductivityError("Give a brief topic overview (a few words is enough).", 400)

    if event_class_id:
        try:
            from app.models.event_class import EventClass

            event_class = (
                db.query(EventClass).filter(EventClass.id == event_class_id).first()
            )
            if event_class:
                unit_id = unit_id or event_class.unit_id
                class_title = class_title or event_class.title
                class_date = class_date or event_class.starts_at
        except Exception:
            pass

    if unit_id:
        enrollment = (
            db.query(UnitMembership)
            .filter(
                UnitMembership.user_id == user_id,
                UnitMembership.unit_id == unit_id,
                UnitMembership.status == "active",
            )
            .first()
        )
        if not enrollment:
            # Not fatal — the student may still record the missed class.
            unit_id = unit_id

    row = MissedClassCatchUp(
        user_id=user_id, unit_id=unit_id, event_class_id=event_class_id,
        class_title=class_title, class_date=class_date or _now(),
        topic_overview=topic_overview, status="recorded",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Catch-Up Resource Discovery Service
# ============================================================================

def discover_resources(
    db: Session, *, catchup_id: str, user_id: str, use_ai: bool = False,
) -> MissedClassCatchUp:
    row = _require(db, catchup_id, user_id)
    row.status = "discovering"
    db.commit()

    candidates: list[dict] = []
    topic = (row.topic_overview or "").lower()

    # 1. Unit learning materials (Module 002)
    if row.unit_id:
        try:
            from app.models.upload import UploadFile

            for f in (
                db.query(UploadFile)
                .filter(UploadFile.unit_id == row.unit_id)
                .limit(30)
                .all()
            ):
                title = getattr(f, "file_name", None) or getattr(f, "original_name", "Material")
                candidates.append({
                    "source": "unit_material", "id": getattr(f, "id", None),
                    "title": title,
                    "url": getattr(f, "file_url", None) or getattr(f, "url", None),
                    "score": _text_match(title, topic),
                })
        except Exception:
            pass

    # 2. Unit Rep shared resources (Module 004)
    if row.unit_id:
        try:
            from app.models.unit_representation import UnitSharedResource

            for r in (
                db.query(UnitSharedResource)
                .filter(UnitSharedResource.unit_id == row.unit_id)
                .limit(30)
                .all()
            ):
                candidates.append({
                    "source": "unit_rep_resource", "id": r.id,
                    "title": r.title, "url": getattr(r, "resource_url", None),
                    "ai_scanned": True,
                    "score": _text_match(r.title, topic) + 0.15,
                })
        except Exception:
            pass

    # 3. Question bank items (Module 005)
    if row.unit_id:
        try:
            from app.models.assessment import Question

            for q in (
                db.query(Question)
                .filter(Question.unit_id == row.unit_id)
                .limit(40)
                .all()
            ):
                stem = getattr(q, "question_text", None) or getattr(q, "text", "") or ""
                candidates.append({
                    "source": "question_bank", "id": getattr(q, "id", None),
                    "title": stem[:140],
                    "score": _text_match(stem, topic),
                })
        except Exception:
            pass

    # Rank. Non-AI mode always returns whatever the plain filter found.
    candidates.sort(key=lambda c: c.get("score", 0), reverse=True)
    selected = candidates[:MAX_AI_CANDIDATES]

    discovery_mode = "plain"
    if use_ai and len(candidates) > MAX_AI_CANDIDATES:
        try:
            selected, log_id = _ai_rank(db, user_id=user_id, catchup=row,
                                        candidates=candidates)
            discovery_mode = "ai"
        except (allowance.AIAllowanceError, ProductivityError) as exc:
            # AI is optional — fall back to the plain ranking rather than failing.
            discovery_mode = "plain"
            _record_ai_fallback(row, str(exc))

    row.resources = selected
    row.discovery_mode = discovery_mode
    row.status = "resources_found"
    db.commit()
    db.refresh(row)
    return row


def _ai_rank(db: Session, *, user_id: str, catchup: MissedClassCatchUp,
             candidates: list[dict]) -> tuple[list[dict], str]:
    """One AI request = one ranking operation."""
    log = allowance.consume(
        db, user_id, feature="productivity.catchup_discovery",
        source_type="missed_class", source_id=catchup.id)
    listing = "\n".join(
        f"{i}. {c['title']}" for i, c in enumerate(candidates[:60]))
    try:
        result = ai.chat_completion(
            [
                {"role": "system",
                 "content": "Return a JSON array of the indices most relevant to the "
                            "student's topic, most relevant first. JSON only."},
                {"role": "user",
                 "content": f"Topic: {catchup.topic_overview}\n\nResources:\n{listing}"},
            ],
            max_tokens=400,
        )
    except Exception as exc:
        allowance.refund(db, log.id, reason=str(exc))
        raise ProductivityError(f"AI provider error: {exc}", 502)

    indices = ai._parse_json(result or "")
    if not isinstance(indices, list):
        allowance.refund(db, log.id, reason="unparseable ranking")
        return candidates[:MAX_AI_CANDIDATES], log.id

    ranked: list[dict] = []
    for idx in indices:
        try:
            i = int(idx)
        except (TypeError, ValueError):
            continue
        if 0 <= i < len(candidates) and candidates[i] not in ranked:
            entry = dict(candidates[i])
            entry["ai_ranked"] = True
            ranked.append(entry)
    if not ranked:
        return candidates[:MAX_AI_CANDIDATES], log.id
    return ranked[:MAX_AI_CANDIDATES], log.id


def _record_ai_fallback(row: MissedClassCatchUp, reason: str) -> None:
    row.ai_summary_label = "ai_unavailable"


def _text_match(text: str, topic: str) -> float:
    if not text or not topic:
        return 0.0
    words = {w for w in topic.split() if len(w) > 3}
    if not words:
        return 0.0
    lowered = text.lower()
    hits = sum(1 for w in words if w in lowered)
    return round(hits / len(words), 3)


# ============================================================================
# AI Summary Service — clearly labelled, never feeds the competence profile
# ============================================================================

AI_SUMMARY_LABEL = "AI-generated summary — not verified by your institution"


def generate_ai_summary(
    db: Session, *, catchup_id: str, user_id: str,
) -> MissedClassCatchUp:
    row = _require(db, catchup_id, user_id)

    log = allowance.consume(
        db, user_id, feature="productivity.ai_summary",
        source_type="missed_class", source_id=row.id)
    try:
        summary = ai.chat_completion(
            [
                {"role": "system",
                 "content": "You explain a single academic topic to a student who missed "
                            "the class. Short, structured, and honest about uncertainty."},
                {"role": "user",
                 "content": (
                     f"Topic overview from the student: {row.topic_overview}\n"
                     f"Class: {row.class_title or 'a class'}\n"
                     "Give a concise catch-up summary with key points and what to "
                     "practise next."
                 )},
            ],
            max_tokens=900,
        )
    except Exception as exc:
        allowance.refund(db, log.id, reason=str(exc))
        raise ProductivityError(f"AI provider error: {exc}", 502)

    if not summary:
        allowance.refund(db, log.id, reason="empty summary")
        raise ProductivityError("AI provider returned no content.", 502)

    row.ai_summary = summary
    row.ai_summary_label = AI_SUMMARY_LABEL
    row.status = "summarised"
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Catch-Up Task Service
# ============================================================================

def create_catch_up_task(
    db: Session, *, catchup_id: str, user_id: str, due_date: datetime | None = None,
) -> ProductivityTask:
    row = _require(db, catchup_id, user_id)

    if due_date is None:
        due_date = row.academic_week_ends_at or _end_of_academic_week(row.class_date or _now())

    task = ProductivityTask(
        user_id=user_id,
        title=f"Catch up: {row.topic_overview[:120]}",
        description=(
            f"Catch-up for {row.class_title or 'a missed class'}.\n"
            f"{row.ai_summary or ''}".strip()
        ),
        category="catch_up", priority="medium", status="todo",
        due_date=due_date, linked_type="unit", linked_id=row.unit_id,
        source="missed_class", source_ref_id=row.id,
    )
    db.add(task)
    row.catch_up_task_id = task.id
    row.status = "task_created"
    db.commit()
    db.refresh(task)
    db.refresh(row)

    notify.emit(
        db, user_id=user_id, event_key="productivity.catchup.task_created",
        subject="Catch-up task created",
        body=f"Due {due_date.date().isoformat()}. You can adjust the date.",
        source_type="missed_class", source_id=row.id,
    )
    return task


def complete_catchup(db: Session, *, catchup_id: str, user_id: str) -> MissedClassCatchUp:
    row = _require(db, catchup_id, user_id)
    row.status = "completed"
    db.commit()
    db.refresh(row)
    return row


def _end_of_academic_week(reference: datetime) -> datetime:
    days_until_sunday = 6 - reference.weekday()
    end = reference + timedelta(days=days_until_sunday)
    return end.replace(hour=23, minute=59, second=0, microsecond=0)


# ============================================================================
# Missed Class Catch-Up Notifier — one reminder, no nagging, no escalation
# ============================================================================

def notify_overdue_catchups(db: Session, *, limit: int = 200) -> int:
    now = _now()
    rows = (
        db.query(MissedClassCatchUp)
        .filter(
            MissedClassCatchUp.status != "completed",
            MissedClassCatchUp.catch_up_task_id.isnot(None),
        )
        .limit(limit)
        .all()
    )
    sent = 0
    for row in rows:
        task = (
            db.query(ProductivityTask)
            .filter(ProductivityTask.id == row.catch_up_task_id)
            .first()
        )
        if not task or task.status == "completed" or not task.due_date:
            continue
        if task.due_date >= now or task.overdue_notified_at:
            continue
        notify.emit(
            db, user_id=row.user_id, event_key="productivity.catchup.overdue",
            subject="Your catch-up task is past due",
            body=f"\"{task.title}\" is overdue. Reschedule it or close it out.",
            source_type="missed_class", source_id=row.id,
        )
        task.overdue_notified_at = now
        sent += 1
    if sent:
        db.commit()
    return sent


def list_catchups(db: Session, *, user_id: str, limit: int = 50) -> list[MissedClassCatchUp]:
    return (
        db.query(MissedClassCatchUp)
        .filter(MissedClassCatchUp.user_id == user_id)
        .order_by(MissedClassCatchUp.created_at.desc())
        .limit(limit)
        .all()
    )


def _require(db: Session, catchup_id: str, user_id: str) -> MissedClassCatchUp:
    row = db.query(MissedClassCatchUp).filter(MissedClassCatchUp.id == catchup_id).first()
    if not row:
        raise ProductivityError("Catch-up record not found.", 404)
    if row.user_id != user_id:
        raise ProductivityError("This catch-up belongs to another student.", 403)
    return row
