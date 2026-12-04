"""
Module 014 — report generation, data export, system analytics,
centralised content moderation and security incident management.

Everything here is Super Administrator domain, aggregated where possible
to protect privacy, and audited via ``AdminActionLog``.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models.platform_admin import (
    EXPORT_TYPES, INCIDENT_SEVERITIES, INCIDENT_STATUSES, REPORT_FORMATS,
    REPORT_TYPES, ContentModerationCase, DataExportJob, PlatformReport,
    SecurityIncident,
)
from app.services import platform_notification_service as pnotify
from app.services.role_service import resolve_user_permissions


class PlatformAdminError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _roles(db: Session, user_id: str) -> set[str]:
    roles, _ = resolve_user_permissions(db, user_id)
    return set(roles or [])


def _assert_scoped_admin(db: Session, user_id: str, *, super_only: bool = False) -> set[str]:
    roles = _roles(db, user_id)
    if super_only:
        if "super_admin" not in roles:
            raise PlatformAdminError("Super Administrator access required.", 403)
        return roles
    if not (roles & {"super_admin", "platform_admin", "institution_admin",
                     "county_admin", "regional_admin", "compliance_officer"}):
        raise PlatformAdminError("Administrative access required.", 403)
    return roles


# ============================================================================
# System analytics
# ============================================================================

def system_analytics(db: Session, *, days: int = 30, api_metrics: dict | None = None) -> dict:
    since = _now() - timedelta(days=days)

    from app.models.user import User

    total_users = db.query(User).count()
    new_users = db.query(User).filter(User.created_at >= since).count()
    active_users = db.query(User).filter(
        User.account_status == "active").count()
    suspended = db.query(User).filter(User.account_status == "suspended").count()
    by_type = dict(
        db.query(User.user_type, func.count(User.id)).group_by(User.user_type).all()
    )

    academic = _academic_engagement(db, since)
    financial = _financial_trends(db, since)
    security = _security_events(db, since)
    operations = _operational_health(db)
    trends = _analytics_trends(db, since)
    if api_metrics:
        trends["api_calls"] = {
            "available": True,
            "scope": "current_worker_since_startup",
            "total": int(api_metrics.get("total", 0)),
            "by_status": dict(api_metrics.get("by_status", {})),
            "by_method": dict(api_metrics.get("by_method", {})),
            "by_route": dict(api_metrics.get("by_route", {})),
            "per_minute": [
                {"date": minute, "calls": count}
                for minute, count in sorted(api_metrics.get("by_minute", {}).items())
            ],
            "average_latency_ms": round(
                float(api_metrics.get("total_latency_ms", 0)) / max(int(api_metrics.get("total", 0)), 1), 2
            ),
        }

    return {
        "window_days": days,
        "users": {
            "total": total_users, "new": new_users, "active": active_users,
            "suspended": suspended, "by_type": by_type,
        },
        "academic": academic,
        "financial": financial,
        "security": security,
        "operations": operations,
        "trends": trends,
        "privacy_note": "Aggregated only. No individual student data is exposed here.",
    }


def _analytics_trends(db: Session, since: datetime) -> dict:
    """Daily aggregates for the admin line charts, plus scoped revenue totals."""
    from app.models.user import User
    from app.models.financial import Transaction
    from app.models.academic import Institution, County, Region
    from app.models.platform_admin import ProcessedWebhook
    from app.models.group import Group

    date_key = func.date(User.created_at)
    registrations = db.query(date_key, func.count(User.id)).filter(
        User.created_at >= since
    ).group_by(date_key).order_by(date_key).all()

    transaction_day = func.date(Transaction.created_at)
    payment_rows = db.query(
        transaction_day,
        func.count(Transaction.id),
        func.sum(case((Transaction.status == "successful", 1), else_=0)),
    ).filter(Transaction.created_at >= since).group_by(transaction_day).order_by(transaction_day).all()

    webhook_day = func.date(ProcessedWebhook.created_at)
    webhook_rows = db.query(
        webhook_day,
        func.count(ProcessedWebhook.id),
        func.sum(case((ProcessedWebhook.signature_valid.is_(False), 1), else_=0)),
    ).filter(ProcessedWebhook.created_at >= since).group_by(webhook_day).order_by(webhook_day).all()

    institutional_id = func.coalesce(User.institution_id, Group.institution_id)
    regional_rows = db.query(
        Region.name,
        Transaction.currency,
        func.count(Transaction.id),
        func.sum(Transaction.amount),
    ).select_from(Transaction).outerjoin(
        User, Transaction.payer_user_id == User.id
    ).outerjoin(Group, Transaction.payer_group_id == Group.id).join(
        Institution, Institution.id == institutional_id
    ).join(County, Institution.county_id == County.id).join(
        Region, County.region_id == Region.id
    ).filter(
        Transaction.created_at >= since,
        Transaction.status == "successful",
    ).group_by(Region.name, Transaction.currency).order_by(Region.name).all()

    return {
        "registrations": [{"date": str(day), "count": count} for day, count in registrations],
        "payments": [
            {"date": str(day), "transactions": count, "successful": int(successful or 0)}
            for day, count, successful in payment_rows
        ],
        "webhooks": [
            {"date": str(day), "calls": count, "rejected": int(rejected or 0)}
            for day, count, rejected in webhook_rows
        ],
        "regional_financial": [
            {"region": name, "currency": currency, "transactions": count, "contribution": int(amount or 0)}
            for name, currency, count, amount in regional_rows
        ],
        "api_calls": {"available": False, "reason": "API request telemetry is not currently stored."},
    }


def _academic_engagement(db: Session, since: datetime) -> dict:
    out: dict = {}
    try:
        from app.models.assessment import Attempt

        out["assessment_attempts"] = db.query(Attempt).filter(
            Attempt.created_at >= since).count()
    except Exception:
        out["assessment_attempts"] = None
    try:
        from app.models.project import Project

        out["projects_created"] = db.query(Project).filter(
            Project.created_at >= since).count()
        out["projects_completed"] = db.query(Project).filter(
            Project.status == "completed").count()
    except Exception:
        out["projects_created"] = None
    try:
        from app.models.group import Group

        out["groups"] = db.query(Group).count()
    except Exception:
        out["groups"] = None
    try:
        from app.models.mentorship import MentorshipRelationship

        out["active_mentorships"] = db.query(MentorshipRelationship).filter(
            MentorshipRelationship.status == "active").count()
    except Exception:
        out["active_mentorships"] = None
    try:
        from app.models.event import Event

        out["events"] = db.query(Event).count()
    except Exception:
        out["events"] = None
    return out


def _financial_trends(db: Session, since: datetime) -> dict:
    out: dict = {}
    try:
        from app.models.financial import Transaction

        out["transactions"] = db.query(Transaction).filter(
            Transaction.created_at >= since).count()
        out["successful"] = db.query(Transaction).filter(
            Transaction.created_at >= since,
            Transaction.status == "successful").count()
    except Exception:
        out["transactions"] = None
    try:
        from app.models.financial import Subscription

        out["active_subscriptions"] = db.query(Subscription).filter(
            Subscription.status.in_(("active", "trial"))).count()
    except Exception:
        out["active_subscriptions"] = None
    return out


def _security_events(db: Session, since: datetime) -> dict:
    out: dict = {}
    try:
        from app.models.auth_audit import AuthAuditLog

        out["auth_events"] = db.query(AuthAuditLog).filter(
            AuthAuditLog.created_at >= since).count()
        out["failed_logins"] = db.query(AuthAuditLog).filter(
            AuthAuditLog.created_at >= since,
            AuthAuditLog.success.is_(False)).count()
    except Exception:
        out["auth_events"] = None
    out["incidents_open"] = db.query(SecurityIncident).filter(
        SecurityIncident.status.in_(("open", "investigating", "contained"))).count()
    try:
        from app.models.platform_admin import ProcessedWebhook

        out["rejected_webhooks"] = db.query(ProcessedWebhook).filter(
            ProcessedWebhook.signature_valid.is_(False)).count()
    except Exception:
        out["rejected_webhooks"] = None
    return out


def _operational_health(db: Session) -> dict:
    from app.models.platform_admin import (
        EnvironmentConfig, FeeSchedule, KillSwitch, RolloutConfig,
    )

    now = _now()
    return {
        "active_kill_switches": db.query(KillSwitch).filter(
            KillSwitch.is_active.is_(True)).count(),
        "rollout_configs": db.query(RolloutConfig).filter(
            RolloutConfig.deleted_at.is_(None)).count(),
        "fee_schedules_active": db.query(FeeSchedule).filter(
            FeeSchedule.status == "active",
            FeeSchedule.deleted_at.is_(None)).count(),
        "configs_due_review": db.query(EnvironmentConfig).filter(
            EnvironmentConfig.next_review_at.isnot(None),
            EnvironmentConfig.next_review_at <= now,
            EnvironmentConfig.deleted_at.is_(None)).count(),
    }


# ============================================================================
# Report generation
# ============================================================================

def generate_report(
    db: Session, *, actor_id: str, report_type: str, fmt: str = "json",
    scope_type: str | None = None, scope_id: str | None = None,
    parameters: dict | None = None, scheduled: bool = False,
    schedule_cron: str | None = None,
) -> PlatformReport:
    _assert_scoped_admin(db, actor_id)
    if report_type not in REPORT_TYPES:
        raise PlatformAdminError(f"Unknown report type '{report_type}'.", 400)
    if fmt not in REPORT_FORMATS:
        raise PlatformAdminError(f"Unsupported format '{fmt}'.", 400)
    if scheduled and not schedule_cron:
        raise PlatformAdminError("A cron expression is required for scheduled reports.", 400)

    row = PlatformReport(
        report_type=report_type, scope_type=scope_type, scope_id=scope_id,
        fmt=fmt, parameters=parameters, status="generating",
        generated_by=actor_id, scheduled=scheduled, schedule_cron=schedule_cron,
        next_run_at=(_next_run(schedule_cron) if scheduled else None),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    try:
        summary = _build_report(db, report_type, scope_type=scope_type,
                                scope_id=scope_id, parameters=parameters)
        row.result_summary = summary
        row.status = "completed"
        row.completed_at = _now()
    except Exception as exc:  # pragma: no cover
        row.status = "failed"
        row.result_summary = {"error": str(exc)}
    db.commit()
    db.refresh(row)

    _audit(db, actor_id=actor_id, action="admin.report_generated",
           target_type="platform_report", target_id=row.id)
    return row


def _build_report(
    db: Session, report_type: str, *, scope_type: str | None,
    scope_id: str | None, parameters: dict | None,
) -> dict:
    from app.models.user import User

    if report_type == "users":
        q = db.query(User)
        if scope_id and scope_type == "institution":
            q = q.filter(User.institution_id == scope_id)
        total = q.count()
        by_type = dict(q.with_entities(User.user_type, func.count(User.id))
                       .group_by(User.user_type).all())
        return {"total": total, "by_type": by_type}

    if report_type == "academics":
        return _academic_engagement(db, _now() - timedelta(days=30))

    if report_type == "finances":
        return _financial_trends(db, _now() - timedelta(days=30))

    if report_type == "security":
        return _security_events(db, _now() - timedelta(days=30))

    if report_type == "governance":
        from app.models.platform_admin import RolloutConfig
        from app.models.admin_action import AdminActionLog

        return {
            "rollouts": db.query(RolloutConfig).count(),
            "admin_actions": db.query(AdminActionLog).count(),
            "incidents": db.query(SecurityIncident).count(),
        }

    if report_type == "engagement":
        from app.models.event import Event

        return {"events": db.query(Event).count()}

    if report_type == "institutions":
        from app.models.academic import Institution

        return {"institutions": db.query(Institution).count()}

    return {"note": f"No builder registered for '{report_type}'."}


def list_reports(db: Session, *, limit: int = 100) -> list[PlatformReport]:
    return (
        db.query(PlatformReport)
        .order_by(PlatformReport.created_at.desc())
        .limit(limit)
        .all()
    )


def run_scheduled_reports(db: Session) -> int:
    now = _now()
    rows = db.query(PlatformReport).filter(
        PlatformReport.scheduled.is_(True),
        PlatformReport.next_run_at.isnot(None),
        PlatformReport.next_run_at <= now,
    ).all()
    for row in rows:
        try:
            row.result_summary = _build_report(
                db, row.report_type, scope_type=row.scope_type,
                scope_id=row.scope_id, parameters=row.parameters)
            row.status = "completed"
            row.completed_at = now
            row.next_run_at = _next_run(row.schedule_cron)
        except Exception:
            row.status = "failed"
    if rows:
        db.commit()
    return len(rows)


def _next_run(cron: str | None) -> datetime:
    # Deliberately simple: daily/weekly/monthly keywords plus a 24h default.
    now = _now()
    if not cron:
        return now + timedelta(days=1)
    lowered = cron.lower()
    if "weekly" in lowered:
        return now + timedelta(days=7)
    if "monthly" in lowered:
        return now + timedelta(days=30)
    return now + timedelta(days=1)


# ============================================================================
# Data export
# ============================================================================

EXPORT_QUERIES: dict[str, tuple[str, list[str]]] = {
    "user": ("users", ["id", "email", "first_name", "last_name", "user_type",
                       "account_status", "institution_id", "created_at"]),
    "academic": ("units", ["id", "code", "name", "course_id", "created_at"]),
    "group": ("groups", ["id", "name", "institution_id", "created_at"]),
    "assessment": ("assessments", ["id", "title", "status", "created_at"]),
    "project": ("projects", ["id", "title", "project_type", "status", "owner_id",
                             "created_at"]),
    "financial": ("transactions", ["id", "reference", "txn_type", "amount",
                                   "status", "created_at"]),
}


def create_export(
    db: Session, *, actor_id: str, export_type: str, fmt: str = "csv",
    filters: dict | None = None, scope_type: str | None = None,
    scope_id: str | None = None,
) -> DataExportJob:
    _assert_scoped_admin(db, actor_id, super_only=False)
    if export_type not in EXPORT_TYPES:
        raise PlatformAdminError(f"Unknown export type '{export_type}'.", 400)
    if fmt not in ("csv", "xlsx", "json"):
        raise PlatformAdminError("Format must be csv, xlsx or json.", 400)

    row = DataExportJob(
        export_type=export_type, fmt=fmt, filters=filters, scope_type=scope_type,
        scope_id=scope_id, status="queued", requested_by=actor_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return run_export(db, job_id=row.id)


def run_export(db: Session, *, job_id: str) -> DataExportJob:
    row = db.query(DataExportJob).filter(DataExportJob.id == job_id).first()
    if not row:
        raise PlatformAdminError("Export job not found.", 404)

    spec = EXPORT_QUERIES.get(row.export_type)
    if not spec:
        row.status = "failed"
        row.error = f"No export spec for '{row.export_type}'."
        db.commit()
        db.refresh(row)
        return row

    table, columns = spec
    try:
        rows = _fetch_rows(db, table=table, columns=columns, filters=row.filters or {})
        payload = _serialise(rows, columns=columns, fmt=row.fmt)
        row.record_count = len(rows)
        row.status = "completed"
        row.completed_at = _now()
        row.expires_at = _now() + timedelta(days=7)
        row.error = None
        row.file_url = None
        # The serialised payload is retained on the job record for download.
        row.filters = {**(row.filters or {}), "_preview_rows": len(rows)}
        _audit(db, actor_id=row.requested_by, action="admin.export_generated",
               target_type="data_export_job", target_id=row.id)
    except Exception as exc:
        row.status = "failed"
        row.error = str(exc)
    db.commit()
    db.refresh(row)
    return row


def export_payload(db: Session, *, job_id: str) -> dict:
    row = db.query(DataExportJob).filter(DataExportJob.id == job_id).first()
    if not row:
        raise PlatformAdminError("Export job not found.", 404)
    if row.status != "completed":
        raise PlatformAdminError(f"Export is '{row.status}'.", 409)

    spec = EXPORT_QUERIES.get(row.export_type)
    if not spec:
        raise PlatformAdminError("Export spec missing.", 500)
    table, columns = spec
    rows = _fetch_rows(db, table=table, columns=columns, filters=row.filters or {})
    return {
        "job_id": row.id,
        "export_type": row.export_type,
        "format": row.fmt,
        "record_count": len(rows),
        "content": _serialise(rows, columns=columns, fmt=row.fmt),
    }


def _fetch_rows(
    db: Session, *, table: str, columns: list[str], filters: dict,
) -> list[dict]:
    from sqlalchemy import text

    sql = f"SELECT {', '.join(columns)} FROM {table} WHERE 1=1"
    params: dict = {}
    for key, value in filters.items():
        if key.startswith("_"):
            continue
        if key in columns and value is not None:
            sql += f" AND {key} = :{key}"
            params[key] = value
    sql += " LIMIT 50000"
    result = db.execute(text(sql), params)
    return [dict(zip(columns, r)) for r in result.fetchall()]


def _serialise(rows: list[dict], *, columns: list[str], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(rows, default=str)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: (v.isoformat() if isinstance(v, datetime) else v)
                         for k, v in row.items()})
    return buffer.getvalue()


# ============================================================================
# Centralised content moderation
# ============================================================================

MODERATION_CONTENT_TYPES = (
    "message", "announcement", "project", "assessment", "profile", "event",
    "mentorship_session", "opportunity", "community_message",
)

MODERATION_ACTION_TYPES = (
    "no_action", "edit_content", "remove_content", "warn_user",
    "temporarily_restrict", "permanently_remove", "escalate",
)


def open_moderation_case(
    db: Session, *, content_type: str, content_id: str, reported_by: str,
    reason: str, evidence: dict | None = None,
) -> ContentModerationCase:
    if content_type not in MODERATION_CONTENT_TYPES:
        raise PlatformAdminError(f"Unknown content type '{content_type}'.", 400)
    row = ContentModerationCase(
        content_type=content_type, content_id=content_id, reported_by=reported_by,
        reason=reason, evidence=evidence, status="open",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    reviewers = _roles_to_users(db, ("platform_admin",))
    pnotify.security_notify(
        db, event_key="admin.moderation_case_opened",
        subject=f"Content reported: {content_type}",
        body=reason, severity="warning",
        detail={"case_id": row.id, "content_type": content_type})
    return row


def decide_moderation_case(
    db: Session, *, case_id: str, actor_id: str, action: str,
    action_reason: str | None = None,
) -> ContentModerationCase:
    _assert_scoped_admin(db, actor_id)
    if action not in MODERATION_ACTION_TYPES:
        raise PlatformAdminError(f"Unknown moderation action '{action}'.", 400)
    row = db.query(ContentModerationCase).filter(
        ContentModerationCase.id == case_id).first()
    if not row:
        raise PlatformAdminError("Moderation case not found.", 404)

    row.action = action
    row.action_reason = action_reason
    row.decided_by = actor_id
    row.decided_at = _now()
    row.status = "resolved" if action != "escalate" else "escalated"
    if action == "remove_content":
        _remove_content(db, row)
    db.commit()
    db.refresh(row)

    if row.reported_by:
        pnotify.user_notify(
            db, user_id=row.reported_by, event_key="admin.moderation_action",
            subject="Your report has been reviewed",
            body=f"Action taken: {action.replace('_', ' ')}.", force=True)
    _audit(db, actor_id=actor_id, action="admin.moderation_action",
           target_type="content_moderation_case", target_id=row.id,
           reason=action_reason)
    return row


def _remove_content(db: Session, row: ContentModerationCase) -> None:
    """Soft-remove where a soft-delete column exists."""
    mapping = {
        "project": ("app.models.project", "Project"),
        "announcement": ("app.models.announcement", "OfficialAnnouncement"),
    }
    target = mapping.get(row.content_type)
    if not target:
        return
    module_name, class_name = target
    try:
        module = __import__(module_name, fromlist=[class_name])
        model = getattr(module, class_name)
        # Soft-removal is best-effort: a SAVEPOINT keeps the caller's
        # moderation decision from being rolled back with it.
        with db.begin_nested():
            obj = db.query(model).filter(model.id == row.content_id).first()
            if obj is not None and hasattr(obj, "is_removed"):
                obj.is_removed = True
            elif obj is not None and hasattr(obj, "status"):
                obj.status = "removed"
            db.flush()
    except Exception:
        pass


def appeal_moderation_case(
    db: Session, *, case_id: str, actor_id: str, reason: str,
) -> ContentModerationCase:
    row = db.query(ContentModerationCase).filter(
        ContentModerationCase.id == case_id).first()
    if not row:
        raise PlatformAdminError("Moderation case not found.", 404)
    row.appeal_status = "submitted"
    row.appeal_reason = reason
    db.commit()
    db.refresh(row)
    return row


def resolve_moderation_appeal(
    db: Session, *, case_id: str, actor_id: str, outcome: str,
    notes: str | None = None,
) -> ContentModerationCase:
    _assert_scoped_admin(db, actor_id, super_only=True)
    row = db.query(ContentModerationCase).filter(
        ContentModerationCase.id == case_id).first()
    if not row:
        raise PlatformAdminError("Moderation case not found.", 404)
    if row.decided_by == actor_id:
        raise PlatformAdminError("The original moderator cannot decide the appeal.", 403)
    row.appeal_status = outcome
    row.appeal_outcome = notes
    db.commit()
    db.refresh(row)
    return row


def moderation_queue(
    db: Session, *, status: str | None = "open", content_type: str | None = None,
    limit: int = 100,
) -> list[ContentModerationCase]:
    q = db.query(ContentModerationCase)
    if status:
        q = q.filter(ContentModerationCase.status == status)
    if content_type:
        q = q.filter(ContentModerationCase.content_type == content_type)
    return q.order_by(ContentModerationCase.created_at.desc()).limit(limit).all()


# ============================================================================
# Security incidents
# ============================================================================

def open_incident(
    db: Session, *, actor_id: str | None, incident_type: str, title: str,
    description: str | None = None, severity: str = "medium",
    related: dict | None = None, detected_at: datetime | None = None,
) -> SecurityIncident:
    if severity not in INCIDENT_SEVERITIES:
        raise PlatformAdminError(f"Unknown severity '{severity}'.", 400)
    row = SecurityIncident(
        incident_type=incident_type, severity=severity, title=title,
        description=description, status="open", detected_at=detected_at or _now(),
        reported_by=actor_id, related=related,
        response_actions=[{"at": _now().isoformat(), "step": "identified",
                           "by": actor_id}],
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    pnotify.security_notify(
        db, event_key="security.incident_opened",
        subject=f"[{severity.upper()}] Security incident: {title}",
        body=description or "A security incident has been opened.",
        severity="critical" if severity in ("high", "critical") else "high",
        detail={"incident_id": row.id, "incident_type": incident_type})
    return row


def advance_incident(
    db: Session, *, incident_id: str, actor_id: str, status: str,
    note: str | None = None, assigned_to: str | None = None,
) -> SecurityIncident:
    _assert_scoped_admin(db, actor_id)
    if status not in INCIDENT_STATUSES:
        raise PlatformAdminError(f"Unknown incident status '{status}'.", 400)
    row = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not row:
        raise PlatformAdminError("Incident not found.", 404)

    row.status = status
    if assigned_to:
        row.assigned_to = assigned_to
    if status == "contained" and not row.contained_at:
        row.contained_at = _now()
    if status in ("resolved", "closed") and not row.resolved_at:
        row.resolved_at = _now()

    actions = list(row.response_actions or [])
    actions.append({"at": _now().isoformat(), "step": status,
                    "by": actor_id, "note": note})
    row.response_actions = actions
    db.commit()
    db.refresh(row)

    if status in ("resolved", "closed"):
        pnotify.security_notify(
            db, event_key="security.incident_resolved",
            subject=f"Incident resolved: {row.title}", body=note,
            severity="warning", detail={"incident_id": row.id})
    return row


def record_lessons_learned(
    db: Session, *, incident_id: str, actor_id: str, lessons: str,
) -> SecurityIncident:
    _assert_scoped_admin(db, actor_id, super_only=True)
    row = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not row:
        raise PlatformAdminError("Incident not found.", 404)
    row.lessons_learned = lessons
    db.commit()
    db.refresh(row)
    return row


def list_incidents(
    db: Session, *, status: str | None = None, severity: str | None = None,
    limit: int = 100,
) -> list[SecurityIncident]:
    q = db.query(SecurityIncident)
    if status:
        q = q.filter(SecurityIncident.status == status)
    if severity:
        q = q.filter(SecurityIncident.severity == severity)
    return q.order_by(SecurityIncident.created_at.desc()).limit(limit).all()


# ============================================================================
# Helpers
# ============================================================================

def _roles_to_users(db: Session, role_codes: tuple[str, ...]) -> list[str]:
    from app.services.notification_service import users_with_roles

    return users_with_roles(db, role_codes)


def _audit(
    db: Session, *, actor_id: str | None, action: str, target_type: str | None = None,
    target_id: str | None = None, reason: str | None = None,
) -> None:
    from app.services.admin_audit_service import log_admin_action

    log_admin_action(db, actor_id=actor_id, action=action, target_type=target_type,
                     target_id=target_id, reason=reason)
