"""Module 010 — Student Productivity : API router."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas import productivity as s
from app.services import ai_allowance_service as allowance
from app.services import productivity_catchup_service as catchup
from app.services import productivity_service as svc
from app.services.ai_allowance_service import AIAllowanceError
from app.services.productivity_service import ProductivityError

router = APIRouter(tags=["Productivity"])


def _err(e):
    raise HTTPException(getattr(e, "status_code", 400), getattr(e, "message", str(e)))


# ============================================================================
# Time merge + time blocks
# ============================================================================

@router.get("/productivity/week")
def merged_week(current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    return svc.merged_week(db, user_id=current_user.id)


@router.post("/productivity/time-blocks", status_code=201)
def create_time_block(payload: s.TimeBlockCreate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = svc.create_time_block(db, user_id=current_user.id, **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "title": row.title, "block_type": row.block_type}


@router.get("/productivity/time-blocks")
def list_time_blocks(current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    rows = svc.list_time_blocks(db, user_id=current_user.id)
    return [
        {"id": r.id, "title": r.title, "block_type": r.block_type,
         "start_at": r.start_at, "end_at": r.end_at, "is_flexible": r.is_flexible}
        for r in rows
    ]


@router.patch("/productivity/time-blocks/{block_id}")
def update_time_block(block_id: str, payload: s.TimeBlockUpdate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = svc.update_time_block(
            db, block_id=block_id, user_id=current_user.id,
            changes=payload.model_dump(exclude_none=True))
    except ProductivityError as e:
        _err(e)
    return {"id": row.id}


@router.delete("/productivity/time-blocks/{block_id}")
def delete_time_block(block_id: str, current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        svc.delete_time_block(db, block_id=block_id, user_id=current_user.id)
    except ProductivityError as e:
        _err(e)
    return {"status": "deleted"}


# ============================================================================
# Study plans
# ============================================================================

@router.post("/productivity/study-plans", status_code=201)
def create_study_plan(payload: s.StudyPlanCreate,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = svc.create_study_plan(db, user_id=current_user.id, **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "title": row.title, "status": row.status}


@router.post("/productivity/study-plans/{plan_id}/topics", status_code=201)
def add_plan_topic(plan_id: str, payload: s.StudyPlanTopicCreate,
                   current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        row = svc.add_plan_topic(db, plan_id=plan_id, user_id=current_user.id,
                                 **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "title": row.title, "status": row.status}


@router.post("/productivity/study-plan-topics/{topic_id}/complete")
def complete_plan_topic(topic_id: str, current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = svc.complete_plan_topic(db, topic_id=topic_id, user_id=current_user.id)
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


# ============================================================================
# Tasks
# ============================================================================

@router.post("/productivity/tasks", status_code=201)
def create_task(payload: s.TaskCreate, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = svc.create_task(db, user_id=current_user.id, **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "priority": row.priority}


@router.get("/productivity/tasks")
def list_tasks(status: str | None = None, include_closed: bool = False,
               current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    rows = svc.list_tasks(db, user_id=current_user.id, status=status,
                          include_closed=include_closed)
    return [
        {"id": r.id, "title": r.title, "status": r.status, "priority": r.priority,
         "due_date": r.due_date, "linked_type": r.linked_type,
         "linked_id": r.linked_id}
        for r in rows
    ]


@router.patch("/productivity/tasks/{task_id}")
def update_task(task_id: str, payload: s.TaskUpdate,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = svc.update_task(db, task_id=task_id, user_id=current_user.id,
                              changes=payload.model_dump(exclude_none=True))
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.delete("/productivity/tasks/{task_id}")
def delete_task(task_id: str, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        svc.delete_task(db, task_id=task_id, user_id=current_user.id)
    except ProductivityError as e:
        _err(e)
    return {"status": "deleted"}


# ============================================================================
# Goals
# ============================================================================

@router.post("/productivity/goals", status_code=201)
def create_goal(payload: s.GoalCreate, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = svc.create_goal(db, user_id=current_user.id, **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.patch("/productivity/goals/{goal_id}")
def update_goal(goal_id: str, payload: s.GoalUpdate,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = svc.update_goal(db, goal_id=goal_id, user_id=current_user.id,
                              changes=payload.model_dump(exclude_none=True))
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/productivity/goal-milestones/{milestone_id}/complete")
def complete_goal_milestone(milestone_id: str,
                            current_user: User = Depends(get_current_user),
                            db: Session = Depends(get_db)):
    try:
        row = svc.complete_goal_milestone(db, milestone_id=milestone_id,
                                         user_id=current_user.id)
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status,
            "progress_percent": row.progress_percent}


@router.post("/productivity/goals/system/flag-overdue")
def flag_overdue_goals(current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    return {"flagged": svc.flag_overdue_goals(db, user_id=current_user.id)}


# ============================================================================
# Study sessions
# ============================================================================

@router.post("/productivity/sessions/start", status_code=201)
def start_session(payload: s.SessionStart,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = svc.start_session(db, user_id=current_user.id, **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "started_at": row.started_at}


@router.post("/productivity/sessions/{session_id}/end")
def end_session(session_id: str, payload: s.SessionEnd,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = svc.end_session(db, session_id=session_id, user_id=current_user.id,
                              **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "duration_minutes": row.duration_minutes}


@router.post("/productivity/sessions", status_code=201)
def log_retrospective(payload: s.RetrospectiveSession,
                      current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        row = svc.log_retrospective_session(db, user_id=current_user.id,
                                            **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "duration_minutes": row.duration_minutes}


@router.get("/productivity/sessions")
def list_sessions(current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    rows = svc.list_sessions(db, user_id=current_user.id)
    return [
        {"id": r.id, "unit_id": r.unit_id, "topic": r.topic, "started_at": r.started_at,
         "duration_minutes": r.duration_minutes, "entry_mode": r.entry_mode,
         "effectiveness_rating": r.effectiveness_rating}
        for r in rows
    ]


# ============================================================================
# Reminders
# ============================================================================

@router.post("/productivity/reminders", status_code=201)
def create_reminder(payload: s.ReminderCreate,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = svc.create_reminder(db, user_id=current_user.id, **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "remind_at": row.remind_at}


@router.post("/productivity/reminders/{reminder_id}/snooze")
def snooze_reminder(reminder_id: str, payload: s.ReminderSnooze,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        row = svc.snooze_reminder(db, reminder_id=reminder_id,
                                  user_id=current_user.id, option=payload.option)
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "remind_at": row.remind_at}


@router.post("/productivity/reminders/{reminder_id}/dismiss")
def dismiss_reminder(reminder_id: str,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = svc.dismiss_reminder(db, reminder_id=reminder_id, user_id=current_user.id)
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/productivity/reminders/dispatch")
def dispatch_reminders(db: Session = Depends(get_db)):
    return {"dispatched": svc.dispatch_due_reminders(db)}


# ============================================================================
# Missed class catch-up
# ============================================================================

@router.post("/productivity/missed-classes", status_code=201)
def mark_missed(payload: s.MissedClassCreate,
                current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    try:
        row = catchup.mark_class_missed(db, user_id=current_user.id,
                                        **payload.model_dump())
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/productivity/missed-classes/{catchup_id}/discover")
def discover_resources(catchup_id: str, use_ai: bool = False,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        row = catchup.discover_resources(db, catchup_id=catchup_id,
                                        user_id=current_user.id, use_ai=use_ai)
    except (ProductivityError, AIAllowanceError) as e:
        _err(e)
    return {"id": row.id, "status": row.status, "mode": row.discovery_mode,
            "resources": row.resources or []}


@router.post("/productivity/missed-classes/{catchup_id}/ai-summary")
def ai_summary(catchup_id: str, current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    try:
        row = catchup.generate_ai_summary(db, catchup_id=catchup_id,
                                         user_id=current_user.id)
    except (ProductivityError, AIAllowanceError) as e:
        _err(e)
    return {"id": row.id, "status": row.status, "summary": row.ai_summary,
            "label": row.ai_summary_label}


@router.post("/productivity/missed-classes/{catchup_id}/task", status_code=201)
def create_catchup_task(catchup_id: str, payload: s.CatchUpTaskCreate,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    try:
        row = catchup.create_catch_up_task(
            db, catchup_id=catchup_id, user_id=current_user.id,
            due_date=payload.due_date)
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "due_date": row.due_date, "title": row.title}


@router.post("/productivity/missed-classes/{catchup_id}/complete")
def complete_catchup(catchup_id: str, current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    try:
        row = catchup.complete_catchup(db, catchup_id=catchup_id,
                                      user_id=current_user.id)
    except ProductivityError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.get("/productivity/missed-classes")
def list_catchups(current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    rows = catchup.list_catchups(db, user_id=current_user.id)
    return [
        {"id": r.id, "unit_id": r.unit_id, "class_title": r.class_title,
         "status": r.status, "topic_overview": r.topic_overview,
         "caught_up": bool(r.catch_up_task_id)}
        for r in rows
    ]


@router.post("/productivity/missed-classes/system/notify-overdue")
def notify_overdue(db: Session = Depends(get_db)):
    return {"notified": catchup.notify_overdue_catchups(db)}


# ============================================================================
# AI allowance
# ============================================================================

@router.get("/ai/catalogue")
def ai_catalogue():
    return allowance.catalogue()


@router.get("/ai/allowance")
def ai_allowance(tier: str = "student_daily",
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return allowance.usage_today(db, current_user.id, tier)


@router.post("/ai/passes", status_code=201)
def purchase_pass(payload: s.AIPassPurchase,
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    try:
        row = allowance.purchase(db, current_user.id, tier=payload.tier,
                                 transaction_id=payload.transaction_id,
                                 auto_renew=payload.auto_renew)
    except AIAllowanceError as e:
        _err(e)
    return {"id": row.id, "tier": row.tier,
            "requests_allocated": row.requests_allocated,
            "expires_at": row.expires_at}


@router.post("/ai/allowance/expire-stale")
def expire_stale(db: Session = Depends(get_db)):
    return {"expired": allowance.expire_stale_passes(db)}


# ============================================================================
# Analytics
# ============================================================================

@router.get("/productivity/insights")
def insights(days: int = Query(30, ge=1, le=365),
             current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    return svc.personal_insights(db, user_id=current_user.id, days=days)


@router.get("/productivity/access")
def access_state(current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    from app.services import access_gate_service as gate

    return gate.resolve_student_state(db, current_user.id)
