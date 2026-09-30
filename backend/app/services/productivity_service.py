"""
Module 010 — Student Productivity core services.

Time Merge, Personal TimeBlock, Study Plan, Task, Goal, Study Session,
Reminder and Productivity Analytics. The module reads live from other
modules and writes only to itself.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.academic import Unit, UnitMembership, Course
from app.models.productivity import (
    GOAL_STATUSES, ProductivityGoal, ProductivityGoalMilestone,
    ProductivityReminder, ProductivityTask, StudyPlan, StudyPlanTopic,
    StudySession, TimeBlock,
)
from app.models.user import User
from app.services import access_gate_service as gate
from app.services import productivity_notification_service as notify
from app.services.ai_allowance_service import AIAllowanceError


class ProductivityError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _tz(db: Session, user_id: str) -> ZoneInfo:
    user = db.query(User).filter(User.id == user_id).first()
    name = (user.timezone if user and user.timezone else "Africa/Nairobi")
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("Africa/Nairobi")


def _ensure_write(db: Session, user_id: str, surface: str = "Productivity") -> None:
    try:
        gate.ensure_can_write(db, user_id, surface=surface)
    except gate.AccessGateError as exc:
        raise ProductivityError(exc.message, exc.status_code)


# ============================================================================
# Time Merge Service (read-only on external modules)
# ============================================================================

def merged_week(
    db: Session, *, user_id: str, week_start: datetime | None = None,
) -> dict:
    """
    Merge academic calendar, class schedule, group timetable, project
    milestones, assessment deadlines and the student's own TimeBlocks
    into one week view. Nothing is written back to the source modules.
    """
    tz = _tz(db, user_id)
    local_now = _now().astimezone(tz)
    if week_start is None:
        start_local = local_now.replace(hour=0, minute=0, second=0, microsecond=0) \
            - timedelta(days=local_now.weekday())
    else:
        start_local = week_start.astimezone(tz)
    end_local = start_local + timedelta(days=7)
    start, end = start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)

    entries: list[dict] = []

    # 1. Class schedule (Events module — class face)
    try:
        from app.models.event_class import EventClass

        classes = (
            db.query(EventClass)
            .filter(
                EventClass.starts_at >= start,
                EventClass.starts_at < end,
                EventClass.status != "cancelled",
            )
            .all()
        )
        for c in classes:
            entries.append({
                "source": "class", "id": c.id, "title": c.title,
                "start": c.starts_at, "end": c.ends_at,
                "mode": "virtual" if c.virtual_link else "physical",
                "unit_id": c.unit_id, "fixed": True,
            })
    except Exception:
        pass

    # 2. Group timetable
    try:
        from app.models.group import GroupMembership, GroupTimetableEntry

        group_ids = [
            r[0] for r in db.query(GroupMembership.group_id).filter(
                GroupMembership.user_id == user_id,
                GroupMembership.status == "active",
            ).all()
        ]
        if group_ids:
            for e in (
                db.query(GroupTimetableEntry)
                .filter(GroupTimetableEntry.timetable_id.in_(group_ids))
                .all()
            ):
                weekdays = getattr(e, "day_of_week", None)
                if weekdays is None:
                    continue
                day_date = start_local + timedelta(days=int(weekdays))
                start_time = getattr(e, "start_time", None)
                end_time = getattr(e, "end_time", None)
                if not start_time or not end_time:
                    continue
                entries.append({
                    "source": "group_timetable",
                    "id": getattr(e, "id", None),
                    "title": getattr(e, "title", None) or getattr(e, "activity", "Group activity"),
                    "start": _combine(day_date, start_time, tz),
                    "end": _combine(day_date, end_time, tz),
                    "unit_id": getattr(e, "unit_id", None),
                    "fixed": True,
                })
    except Exception:
        pass

    # 3. Project milestones and tasks (Projects module)
    try:
        from app.models.project import ProjectMember, ProjectMilestone

        project_ids = [
            r[0] for r in db.query(ProjectMember.project_id).filter(
                ProjectMember.user_id == user_id,
                ProjectMember.status == "active",
            ).all()
        ]
        if project_ids:
            for m in (
                db.query(ProjectMilestone)
                .filter(
                    ProjectMilestone.project_id.in_(project_ids),
                    ProjectMilestone.deadline >= start,
                    ProjectMilestone.deadline < end,
                )
                .all()
            ):
                entries.append({
                    "source": "project_milestone", "id": m.id, "title": m.title,
                    "start": m.deadline, "end": m.deadline,
                    "fixed": False, "high_priority": True,
                })
    except Exception:
        pass

    # 4. Assessment deadlines (Assessment module) — best effort
    try:
        from app.models.assessment import Assessment

        for a in (
            db.query(Assessment)
            .filter(
                Assessment.available_from >= start,
                Assessment.available_from < end,
            )
            .limit(50)
            .all()
        ):
            entries.append({
                "source": "assessment", "id": a.id, "title": a.title,
                "start": a.available_from, "end": getattr(a, "available_until", None),
                "fixed": False, "high_priority": True,
            })
    except Exception:
        pass

    # 5. Personal TimeBlocks + study sessions
    for b in (
        db.query(TimeBlock)
        .filter(
            TimeBlock.user_id == user_id,
            TimeBlock.start_at >= start,
            TimeBlock.start_at < end,
        )
        .all()
    ):
        entries.append({
            "source": "time_block", "id": b.id, "title": b.title,
            "start": b.start_at, "end": b.end_at,
            "block_type": b.block_type, "fixed": b.block_type in ("unavailable", "commitment"),
        })

    entries.sort(key=lambda e: e["start"] or start)
    conflicts = detect_conflicts(entries)
    free = free_windows(entries, start, end)
    return {
        "week_start": start_local,
        "week_end": end_local,
        "timezone": str(tz),
        "entries": entries,
        "conflicts": conflicts,
        "free_windows": free,
    }


def _combine(day, time_str, tz: ZoneInfo) -> datetime:
    if isinstance(time_str, str):
        hh, _, mm = time_str.partition(":")
        try:
            hour, minute = int(hh), int(mm or 0)
        except ValueError:
            hour, minute = 0, 0
    else:
        hour, minute = time_str.hour, time_str.minute
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz) \
        .astimezone(timezone.utc)


def detect_conflicts(entries: list[dict]) -> list[dict]:
    conflicts: list[dict] = []
    for i in range(len(entries)):
        for j in range(i + 1, len(entries)):
            a, b = entries[i], entries[j]
            if not a["start"] or not a["end"] or not b["start"] or not b["end"]:
                continue
            if a["start"] < b["end"] and b["start"] < a["end"]:
                if a["source"] == "time_block" or b["source"] == "time_block":
                    conflicts.append({
                        "a": {"source": a["source"], "id": a["id"], "title": a["title"]},
                        "b": {"source": b["source"], "id": b["id"], "title": b["title"]},
                        "overlap_start": max(a["start"], b["start"]),
                        "overlap_end": min(a["end"], b["end"]),
                    })
    return conflicts


def free_windows(entries: list[dict], start: datetime, end: datetime,
                 min_minutes: int = 45) -> list[dict]:
    busy = sorted(
        [(e["start"], e["end"]) for e in entries
         if e["start"] and e["end"] and e.get("fixed", False)],
        key=lambda x: x[0],
    )
    windows: list[dict] = []
    cursor = start
    for b_start, b_end in busy:
        if b_start - cursor >= timedelta(minutes=min_minutes):
            windows.append({"start": cursor, "end": b_start,
                            "minutes": int((b_start - cursor).total_seconds() // 60)})
        cursor = max(cursor, b_end)
    if end - cursor >= timedelta(minutes=min_minutes):
        windows.append({"start": cursor, "end": end,
                        "minutes": int((end - cursor).total_seconds() // 60)})
    return windows


# ============================================================================
# Personal TimeBlock Service
# ============================================================================

def create_time_block(
    db: Session, *, user_id: str, title: str, start_at: datetime, end_at: datetime,
    block_type: str = "study", notes: str | None = None,
    is_flexible: bool = False, recurrence: dict | None = None,
) -> TimeBlock:
    _ensure_write(db, user_id)
    if block_type not in ("study", "business", "unavailable", "commitment", "personal"):
        raise ProductivityError("Unknown block type.", 400)
    if end_at <= start_at:
        raise ProductivityError("end_at must be after start_at.", 400)

    row = TimeBlock(
        user_id=user_id, title=title, block_type=block_type,
        start_at=start_at, end_at=end_at, timezone=str(_tz(db, user_id)),
        recurrence=recurrence, notes=notes, is_flexible=is_flexible,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_time_blocks(
    db: Session, *, user_id: str, start: datetime | None = None,
    end: datetime | None = None,
) -> list[TimeBlock]:
    q = db.query(TimeBlock).filter(TimeBlock.user_id == user_id)
    if start:
        q = q.filter(TimeBlock.end_at >= start)
    if end:
        q = q.filter(TimeBlock.start_at <= end)
    return q.order_by(TimeBlock.start_at.asc()).all()


def update_time_block(db: Session, *, block_id: str, user_id: str, changes: dict) -> TimeBlock:
    row = _require_owned(db, TimeBlock, block_id, user_id)
    _ensure_write(db, user_id)
    for field in ("title", "start_at", "end_at", "block_type", "notes",
                  "is_flexible", "recurrence"):
        if field in changes and changes[field] is not None:
            setattr(row, field, changes[field])
    if row.end_at <= row.start_at:
        raise ProductivityError("end_at must be after start_at.", 400)
    db.commit()
    db.refresh(row)
    return row


def delete_time_block(db: Session, *, block_id: str, user_id: str) -> None:
    row = _require_owned(db, TimeBlock, block_id, user_id)
    db.delete(row)
    db.commit()


# ============================================================================
# Study Plan Service
# ============================================================================

def create_study_plan(
    db: Session, *, user_id: str, title: str, unit_id: str | None = None,
    objectives: str | None = None, personal_objectives: list | None = None,
    target_date: datetime | None = None, revision_starts_at: datetime | None = None,
    revision_ends_at: datetime | None = None, available_study_hours: float | None = None,
    topics: list | None = None,
) -> StudyPlan:
    _ensure_write(db, user_id)
    if unit_id and not db.query(Unit).filter(Unit.id == unit_id).first():
        raise ProductivityError("Unit not found.", 404)

    row = StudyPlan(
        user_id=user_id, unit_id=unit_id, title=title, objectives=objectives,
        personal_objectives=personal_objectives or [], target_date=target_date,
        revision_starts_at=revision_starts_at, revision_ends_at=revision_ends_at,
        available_study_hours=available_study_hours, status="active",
    )
    db.add(row)
    db.flush()
    for topic in topics or []:
        db.add(StudyPlanTopic(
            study_plan_id=row.id, title=topic.get("title", "Topic"),
            activity=topic.get("activity"), target_date=topic.get("target_date"),
            question_tag=topic.get("question_tag"),
        ))
    db.commit()
    db.refresh(row)
    return row


def add_plan_topic(
    db: Session, *, plan_id: str, user_id: str, title: str,
    activity: str | None = None, target_date: datetime | None = None,
    question_tag: str | None = None,
) -> StudyPlanTopic:
    plan = _require_owned(db, StudyPlan, plan_id, user_id)
    _ensure_write(db, user_id)
    row = StudyPlanTopic(
        study_plan_id=plan.id, title=title, activity=activity,
        target_date=target_date, question_tag=question_tag,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def complete_plan_topic(db: Session, *, topic_id: str, user_id: str) -> StudyPlanTopic:
    row = db.query(StudyPlanTopic).filter(StudyPlanTopic.id == topic_id).first()
    if not row:
        raise ProductivityError("Topic not found.", 404)
    _require_owned(db, StudyPlan, row.study_plan_id, user_id)
    row.status = "completed"
    db.commit()
    db.refresh(row)
    return row


# ============================================================================
# Task Service
# ============================================================================

def create_task(
    db: Session, *, user_id: str, title: str, description: str | None = None,
    category: str | None = None, priority: str = "medium",
    due_date: datetime | None = None, linked_type: str | None = None,
    linked_id: str | None = None,
) -> ProductivityTask:
    _ensure_write(db, user_id)
    if priority not in ("low", "medium", "high", "urgent"):
        raise ProductivityError("Unknown priority.", 400)
    if linked_type and linked_type not in ("unit", "assessment", "project"):
        raise ProductivityError("A task may link to a unit, assessment or project only.", 400)

    row = ProductivityTask(
        user_id=user_id, title=title, description=description, category=category,
        priority=priority, due_date=due_date, linked_type=linked_type,
        linked_id=linked_id, status="todo", source="manual",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    if due_date:
        create_reminder(
            db, user_id=user_id, linked_type="task", linked_id=row.id,
            remind_at=due_date - timedelta(hours=1),
            message=f"Task due: {title}",
        )
    return row


def update_task(db: Session, *, task_id: str, user_id: str, changes: dict) -> ProductivityTask:
    row = _require_owned(db, ProductivityTask, task_id, user_id)
    _ensure_write(db, user_id)
    for field in ("title", "description", "category", "priority", "due_date"):
        if field in changes and changes[field] is not None:
            setattr(row, field, changes[field])
    if "status" in changes and changes["status"]:
        if changes["status"] not in ("todo", "in_progress", "completed", "postponed", "cancelled"):
            raise ProductivityError("Unknown task status.", 400)
        row.status = changes["status"]
        row.completed_at = _now() if changes["status"] == "completed" else None
    db.commit()
    db.refresh(row)
    return row


def list_tasks(
    db: Session, *, user_id: str, status: str | None = None,
    include_closed: bool = False,
) -> list[ProductivityTask]:
    q = db.query(ProductivityTask).filter(ProductivityTask.user_id == user_id)
    if status:
        q = q.filter(ProductivityTask.status == status)
    elif not include_closed:
        q = q.filter(ProductivityTask.status.notin_(("cancelled",)))
    return q.order_by(
        ProductivityTask.due_date.asc().nullslast(),
        ProductivityTask.created_at.desc(),
    ).all()


def delete_task(db: Session, *, task_id: str, user_id: str) -> None:
    row = _require_owned(db, ProductivityTask, task_id, user_id)
    db.delete(row)
    db.commit()


# ============================================================================
# Goal Service
# ============================================================================

def create_goal(
    db: Session, *, user_id: str, title: str, description: str | None = None,
    category: str | None = None, target_date: datetime | None = None,
    linked_type: str | None = None, linked_id: str | None = None,
    milestones: list | None = None,
) -> ProductivityGoal:
    _ensure_write(db, user_id)
    if linked_type and linked_type not in ("assessment", "project", None):
        raise ProductivityError("A goal may link to an assessment or a project only.", 400)

    row = ProductivityGoal(
        user_id=user_id, title=title, description=description, category=category,
        target_date=target_date, status="active", progress_percent=0,
        linked_type=linked_type, linked_id=linked_id,
    )
    db.add(row)
    db.flush()
    for m in milestones or []:
        db.add(ProductivityGoalMilestone(
            goal_id=row.id, title=m.get("title", "Milestone"),
            target_date=m.get("target_date"),
        ))
    db.commit()
    db.refresh(row)
    return row


def complete_goal_milestone(
    db: Session, *, milestone_id: str, user_id: str,
) -> ProductivityGoal:
    milestone = (
        db.query(ProductivityGoalMilestone)
        .filter(ProductivityGoalMilestone.id == milestone_id)
        .first()
    )
    if not milestone:
        raise ProductivityError("Milestone not found.", 404)
    goal = _require_owned(db, ProductivityGoal, milestone.goal_id, user_id)
    _ensure_write(db, user_id)

    milestone.status = "completed"
    milestone.completed_at = _now()

    total = db.query(ProductivityGoalMilestone).filter(
        ProductivityGoalMilestone.goal_id == goal.id).count()
    done = db.query(ProductivityGoalMilestone).filter(
        ProductivityGoalMilestone.goal_id == goal.id,
        ProductivityGoalMilestone.status == "completed").count()
    goal.progress_percent = int(round(100 * done / total)) if total else goal.progress_percent
    if total and done == total:
        goal.status = "achieved"
    db.commit()
    db.refresh(goal)

    notify.emit(
        db, user_id=user_id, event_key="productivity.goal.milestone_reached",
        subject=f"Goal milestone reached: {milestone.title}",
        body=f"{done}/{total} milestones complete on \"{goal.title}\".",
    )
    return goal


def update_goal(db: Session, *, goal_id: str, user_id: str, changes: dict) -> ProductivityGoal:
    row = _require_owned(db, ProductivityGoal, goal_id, user_id)
    _ensure_write(db, user_id)
    for field in ("title", "description", "category", "target_date"):
        if field in changes and changes[field] is not None:
            setattr(row, field, changes[field])
    if "status" in changes and changes["status"] in GOAL_STATUSES:
        row.status = changes["status"]
    db.commit()
    db.refresh(row)
    return row


def flag_overdue_goals(db: Session, *, user_id: str) -> int:
    """Prompt the student once, then leave it alone (§Goal service)."""
    now = _now()
    rows = (
        db.query(ProductivityGoal)
        .filter(
            ProductivityGoal.user_id == user_id,
            ProductivityGoal.status == "active",
            ProductivityGoal.target_date < now,
            ProductivityGoal.overdue_prompted_at.is_(None),
        )
        .all()
    )
    for row in rows:
        row.status = "overdue"
        row.overdue_prompted_at = now
        notify.emit(
            db, user_id=user_id, event_key="productivity.goal.overdue",
            subject=f"Goal past its target date: {row.title}",
            body="This is a single reminder — the goal stays until you decide.",
        )
    if rows:
        db.commit()
    return len(rows)


# ============================================================================
# Study Session Service
# ============================================================================

def start_session(
    db: Session, *, user_id: str, unit_id: str | None = None,
    topic: str | None = None, time_block_id: str | None = None,
) -> StudySession:
    _ensure_write(db, user_id, surface="study sessions")
    row = StudySession(
        user_id=user_id, unit_id=unit_id, topic=topic,
        started_at=_now(), entry_mode="timer", time_block_id=time_block_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def end_session(
    db: Session, *, session_id: str, user_id: str, activities_completed: list | None = None,
    notes: str | None = None, effectiveness_rating: int | None = None,
) -> StudySession:
    row = _require_owned(db, StudySession, session_id, user_id)
    _ensure_write(db, user_id, surface="study sessions")
    if row.ended_at:
        raise ProductivityError("This session has already ended.", 409)
    row.ended_at = _now()
    row.duration_minutes = max(
        1, int((row.ended_at - row.started_at).total_seconds() // 60))
    row.activities_completed = activities_completed or row.activities_completed
    row.notes = notes or row.notes
    if effectiveness_rating is not None:
        if not 1 <= effectiveness_rating <= 5:
            raise ProductivityError("Effectiveness rating must be 1-5.", 400)
        row.effectiveness_rating = effectiveness_rating
    db.commit()
    db.refresh(row)
    return row


def log_retrospective_session(
    db: Session, *, user_id: str, started_at: datetime, ended_at: datetime,
    unit_id: str | None = None, topic: str | None = None,
    activities_completed: list | None = None, notes: str | None = None,
    effectiveness_rating: int | None = None,
) -> StudySession:
    _ensure_write(db, user_id, surface="study sessions")
    if ended_at <= started_at:
        raise ProductivityError("ended_at must be after started_at.", 400)
    row = StudySession(
        user_id=user_id, unit_id=unit_id, topic=topic, started_at=started_at,
        ended_at=ended_at,
        duration_minutes=int((ended_at - started_at).total_seconds() // 60),
        activities_completed=activities_completed or [], notes=notes,
        effectiveness_rating=effectiveness_rating, entry_mode="retrospective",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_sessions(
    db: Session, *, user_id: str, limit: int = 100,
) -> list[StudySession]:
    return (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id)
        .order_by(StudySession.started_at.desc())
        .limit(limit)
        .all()
    )


# ============================================================================
# Reminder Service
# ============================================================================

SNOOZE_OPTIONS = {"15m": timedelta(minutes=15), "1h": timedelta(hours=1),
                  "next_day": timedelta(days=1)}


def create_reminder(
    db: Session, *, user_id: str, linked_type: str, linked_id: str,
    remind_at: datetime, message: str | None = None,
) -> ProductivityReminder:
    if linked_type not in ("task", "session", "goal_milestone"):
        raise ProductivityError("Reminders link to a task, session or goal milestone.", 400)
    row = ProductivityReminder(
        user_id=user_id, linked_type=linked_type, linked_id=linked_id,
        remind_at=remind_at, message=message, status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def snooze_reminder(db: Session, *, reminder_id: str, user_id: str, option: str) -> ProductivityReminder:
    if option not in SNOOZE_OPTIONS:
        raise ProductivityError("Unknown snooze option.", 400)
    row = _require_owned(db, ProductivityReminder, reminder_id, user_id)
    row.status = "snoozed"
    row.snoozed_until = _now() + SNOOZE_OPTIONS[option]
    row.remind_at = row.snoozed_until
    row.snooze_count += 1
    db.commit()
    db.refresh(row)
    return row


def dismiss_reminder(db: Session, *, reminder_id: str, user_id: str) -> ProductivityReminder:
    """Dismissed reminders do not come back."""
    row = _require_owned(db, ProductivityReminder, reminder_id, user_id)
    row.status = "dismissed"
    row.dismissed_at = _now()
    db.commit()
    db.refresh(row)
    return row


def due_reminders(db: Session, *, limit: int = 200) -> list[ProductivityReminder]:
    now = _now()
    return (
        db.query(ProductivityReminder)
        .filter(
            ProductivityReminder.status.in_(("pending", "snoozed")),
            ProductivityReminder.remind_at <= now,
        )
        .order_by(ProductivityReminder.remind_at.asc())
        .limit(limit)
        .all()
    )


def dispatch_reminder(db: Session, reminder: ProductivityReminder) -> None:
    notify.emit(
        db, user_id=reminder.user_id, event_key="productivity.reminder",
        subject=reminder.message or "Productivity reminder",
        body=reminder.message,
        source_type=reminder.linked_type, source_id=reminder.linked_id,
    )
    reminder.status = "sent"
    reminder.sent_at = _now()
    db.commit()


def dispatch_due_reminders(db: Session) -> int:
    rows = due_reminders(db)
    for row in rows:
        dispatch_reminder(db, row)
    return len(rows)


# ============================================================================
# Productivity Analytics Service (personal only — never comparative)
# ============================================================================

def personal_insights(db: Session, *, user_id: str, days: int = 30) -> dict:
    since = _now() - timedelta(days=days)

    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id, StudySession.started_at >= since)
        .all()
    )
    total_minutes = sum(s.duration_minutes or 0 for s in sessions)
    by_hour: dict[int, int] = {}
    by_weekday: dict[int, int] = {}
    tz = _tz(db, user_id)
    for s in sessions:
        local = s.started_at.astimezone(tz)
        by_hour[local.hour] = by_hour.get(local.hour, 0) + (s.duration_minutes or 0)
        by_weekday[local.weekday()] = by_weekday.get(local.weekday(), 0) + (s.duration_minutes or 0)

    tasks = db.query(ProductivityTask).filter(
        ProductivityTask.user_id == user_id).all()
    completed_tasks = sum(1 for t in tasks if t.status == "completed")

    goals = db.query(ProductivityGoal).filter(
        ProductivityGoal.user_id == user_id).all()

    peak_hour = max(by_hour, key=by_hour.get) if by_hour else None
    peak_day = max(by_weekday, key=by_weekday.get) if by_weekday else None

    return {
        "window_days": days,
        "study": {
            "total_minutes": total_minutes,
            "total_hours": round(total_minutes / 60, 1),
            "sessions": len(sessions),
            "average_session_minutes": (
                int(total_minutes / len(sessions)) if sessions else 0
            ),
            "minutes_by_hour": {str(k): v for k, v in sorted(by_hour.items())},
            "minutes_by_weekday": {str(k): v for k, v in sorted(by_weekday.items())},
            "peak_hour": peak_hour,
            "peak_weekday": peak_day,
        },
        "tasks": {
            "total": len(tasks),
            "completed": completed_tasks,
            "completion_rate": (
                round(100 * completed_tasks / len(tasks), 1) if tasks else 0.0
            ),
            "overdue": sum(
                1 for t in tasks
                if t.status not in ("completed", "cancelled")
                and t.due_date and t.due_date < _now()
            ),
        },
        "goals": {
            "total": len(goals),
            "achieved": sum(1 for g in goals if g.status == "achieved"),
            "overdue": sum(1 for g in goals if g.status == "overdue"),
            "average_progress": (
                round(sum(g.progress_percent for g in goals) / len(goals), 1)
                if goals else 0.0
            ),
        },
        "note": "Personal patterns only. No comparison with other students.",
    }


# ============================================================================
# Helpers
# ============================================================================

def _require_owned(db: Session, model, row_id: str, user_id: str):
    row = db.query(model).filter(model.id == row_id).first()
    if not row:
        raise ProductivityError(f"{model.__name__} not found.", 404)
    if row.user_id != user_id:
        raise ProductivityError("This record belongs to another student.", 403)
    return row
