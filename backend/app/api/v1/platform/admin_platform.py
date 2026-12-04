"""Module 014 — System Administration extensions : API router.

Super Administrator domain: pricing, environment configuration,
idempotency, rollout + kill switches, reports, exports, moderation,
incidents and key management. Every write requires step-up authentication
at the API layer.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_super_admin, require_step_up
from app.db.session import get_db
from app.models.user import User
from app.schemas import platform_admin as s
from app.services import encryption_service as crypto
from app.services import environment_config_service as env_svc
from app.services import idempotency_service as idem
from app.services import platform_reporting_service as reporting
from app.services import pricing_service as pricing
from app.services import rollout_service as rollout
from app.services.encryption_service import EncryptionError
from app.services.environment_config_service import EnvironmentConfigError
from app.services.idempotency_service import IdempotencyError
from app.services.platform_reporting_service import PlatformAdminError
from app.services.pricing_service import PricingError
from app.services.rollout_service import RolloutError

router = APIRouter(tags=["Admin-Platform"])


def _err(e):
    raise HTTPException(getattr(e, "status_code", 400), getattr(e, "message", str(e)))


def _actor(request: Request) -> dict:
    return {"ip_address": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent")}


# ============================================================================
# Pricing — /admin/financial/fees
# ============================================================================

@router.get("/admin/financial/fees")
def list_fees(fee_name: str | None = None, environment: str | None = None,
              include_deleted: bool = False,
              current_user: User = Depends(require_super_admin),
              db: Session = Depends(get_db)):
    rows = pricing.list_schedules(db, fee_name=fee_name, environment=environment,
                                  include_deleted=include_deleted)
    return [
        {"id": r.id, "fee_name": r.fee_name, "amount": float(r.amount),
         "currency": r.currency, "environment": r.environment,
         "status": r.status, "version": r.version,
         "effective_from": r.effective_from, "effective_to": r.effective_to,
         "next_review_at": r.next_review_at}
        for r in rows
    ]


@router.get("/admin/financial/fees/{fee_name}/history")
def fee_history(fee_name: str, environment: str = "production",
                current_user: User = Depends(require_super_admin),
                db: Session = Depends(get_db)):
    return pricing.history(db, fee_name=fee_name, environment=environment)


@router.get("/admin/financial/fees/{fee_name}/active")
def active_fee(fee_name: str, environment: str = "production",
               at: str | None = None, current_user: User = Depends(require_super_admin),
               db: Session = Depends(get_db)):
    at_dt = None
    if at:
        from datetime import datetime as _dt

        try:
            at_dt = _dt.fromisoformat(at)
        except ValueError:
            raise HTTPException(400, "Invalid 'at' timestamp.")
    return pricing.get_fee(db, fee_name, environment=environment, at=at_dt)


@router.post("/admin/financial/fees",
             dependencies=[Depends(require_step_up("admin:financial"))])
def set_fee(payload: s.FeeSet, current_user: User = Depends(require_super_admin),
            db: Session = Depends(get_db)):
    try:
        row = pricing.set_fee(db, actor_id=current_user.id, **payload.model_dump())
    except PricingError as e:
        _err(e)
    return {"id": row.id, "fee_name": row.fee_name, "amount": float(row.amount),
            "status": row.status, "version": row.version,
            "effective_from": row.effective_from}


@router.post("/admin/financial/fees/{schedule_id}/review",
             dependencies=[Depends(require_step_up("admin:financial"))])
def review_fee(schedule_id: str, current_user: User = Depends(require_super_admin),
               db: Session = Depends(get_db)):
    try:
        row = pricing.mark_reviewed(db, schedule_id=schedule_id,
                                    actor_id=current_user.id)
    except PricingError as e:
        _err(e)
    return {"id": row.id, "next_review_at": row.next_review_at}


@router.delete("/admin/financial/fees/{schedule_id}",
               dependencies=[Depends(require_step_up("admin:financial"))])
def delete_fee(schedule_id: str, payload: s.FeeDelete,
               current_user: User = Depends(require_super_admin),
               db: Session = Depends(get_db)):
    try:
        row = pricing.soft_delete_fee(db, schedule_id=schedule_id,
                                      actor_id=current_user.id, reason=payload.reason)
    except PricingError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/admin/financial/fees/verify-amount")
def verify_amount(payload: s.AmountVerify,
                  current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    return pricing.verify_amount(db, payload.fee_name, payload.amount,
                                 environment=payload.environment)


@router.post("/admin/financial/fees/system/activate-due")
def activate_due(current_user: User = Depends(require_super_admin),
                 db: Session = Depends(get_db)):
    return {"activated": pricing.activate_due_schedules(db)}


@router.post("/admin/financial/fees/system/review-due")
def review_due(current_user: User = Depends(require_super_admin),
               db: Session = Depends(get_db)):
    return {"due": pricing.review_due_fees(db)}


# ============================================================================
# Environment configuration — /admin/financial/environments
# ============================================================================

@router.get("/admin/financial/environments")
def list_environments(environment: str | None = None, provider: str | None = None,
                      include_deleted: bool = False,
                      current_user: User = Depends(require_super_admin),
                      db: Session = Depends(get_db)):
    return env_svc.list_configs(db, environment=environment, provider=provider,
                                include_deleted=include_deleted)


@router.get("/admin/financial/environments/due-review")
def due_review(current_user: User = Depends(require_super_admin),
               db: Session = Depends(get_db)):
    return env_svc.review_due(db)


@router.get("/admin/financial/environments/{config_key}")
def get_environment(config_key: str, environment: str = "production",
                    decrypt: bool = False,
                    current_user: User = Depends(require_super_admin),
                    db: Session = Depends(get_db)):
    try:
        return env_svc.get_config(
            db, config_key, environment=environment, decrypt=decrypt,
            actor_id=current_user.id)
    except EnvironmentConfigError as e:
        _err(e)


@router.post("/admin/financial/environments",
             dependencies=[Depends(require_step_up("admin:financial"))])
def set_environment(payload: s.EnvironmentConfigSet,
                    current_user: User = Depends(require_super_admin),
                    db: Session = Depends(get_db)):
    try:
        row = env_svc.upsert_config(db, actor_id=current_user.id, **payload.model_dump())
    except EnvironmentConfigError as e:
        _err(e)
    return {"id": row.id, "config_key": row.config_key, "status": row.status,
            "next_review_at": row.next_review_at}


@router.post("/admin/financial/environments/{config_id}/rotate",
             dependencies=[Depends(require_step_up("admin:financial"))])
def rotate_environment(config_id: str, payload: s.EnvironmentConfigRotate,
                       current_user: User = Depends(require_super_admin),
                       db: Session = Depends(get_db)):
    try:
        row = env_svc.rotate_config(
            db, config_id=config_id, actor_id=current_user.id,
            new_value=payload.new_value, reason=payload.reason)
    except EnvironmentConfigError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "next_review_at": row.next_review_at}


@router.post("/admin/financial/environments/{config_id}/review",
             dependencies=[Depends(require_step_up("admin:financial"))])
def review_environment(config_id: str,
                       current_user: User = Depends(require_super_admin),
                       db: Session = Depends(get_db)):
    try:
        row = env_svc.mark_reviewed(db, config_id=config_id, actor_id=current_user.id)
    except EnvironmentConfigError as e:
        _err(e)
    return {"id": row.id, "next_review_at": row.next_review_at}


@router.delete("/admin/financial/environments/{config_id}",
               dependencies=[Depends(require_step_up("admin:financial"))])
def delete_environment(config_id: str, payload: s.EnvironmentConfigDelete,
                       current_user: User = Depends(require_super_admin),
                       db: Session = Depends(get_db)):
    try:
        row = env_svc.soft_delete_config(
            db, config_id=config_id, actor_id=current_user.id, reason=payload.reason)
    except EnvironmentConfigError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/admin/financial/environments/system/review-cycle")
def run_review_cycle(current_user: User = Depends(require_super_admin),
                     db: Session = Depends(get_db)):
    return env_svc.run_review_cycle(db)


@router.post("/admin/financial/environments/system/check-sandbox")
def check_sandbox(environment: str = "production",
                  current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    return env_svc.detect_sandbox_in_production(db, environment)


# ============================================================================
# Idempotency — /admin/financial/idempotency
# ============================================================================

@router.get("/admin/financial/idempotency")
def idempotency_stats(user_id: str | None = None, state: str | None = None,
                      current_user: User = Depends(require_super_admin),
                      db: Session = Depends(get_db)):
    rows = idem.list_keys(db, user_id=user_id, state=state, limit=200)
    return {
        "stats": idem.stats(db),
        "keys": [
            {"id": r.id, "key": r.idempotency_key, "endpoint": r.endpoint,
             "state": r.state, "user_id": r.user_id, "replay_count": r.replay_count,
             "resource_id": r.resource_id, "expires_at": r.expires_at}
            for r in rows
        ],
    }


@router.post("/admin/financial/idempotency/ttl",
             dependencies=[Depends(require_step_up("admin:financial"))])
def set_ttl(payload: s.IdempotencyTtl, current_user: User = Depends(require_super_admin),
            db: Session = Depends(get_db)):
    try:
        hours = idem.set_ttl(db, actor_id=current_user.id, hours=payload.hours)
    except IdempotencyError as e:
        _err(e)
    return {"ttl_hours": hours}


@router.delete("/admin/financial/idempotency/{key_id}")
def expire_key(key_id: str, current_user: User = Depends(require_super_admin),
               db: Session = Depends(get_db)):
    try:
        removed = idem.expire_key(db, idempotency_key_id=key_id,
                                  actor_id=current_user.id)
    except IdempotencyError as e:
        _err(e)
    return {"removed": removed}


@router.post("/admin/financial/idempotency/system/cleanup")
def cleanup_idempotency(older_than_days: int = 90,
                        current_user: User = Depends(require_super_admin),
                        db: Session = Depends(get_db)):
    return {"keys_cleared": idem.clear_expired(db),
            "webhooks_cleared": idem.clear_webhooks(db, older_than_days=older_than_days)}


# ============================================================================
# Rollout — /admin/rollout
# ============================================================================

@router.get("/admin/rollout")
def list_rollouts(scope_type: str | None = None, state: str | None = None,
                  include_deleted: bool = False,
                  current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    rows = rollout.list_rollouts(db, scope_type=scope_type, state=state,
                                 include_deleted=include_deleted)
    return [
        {"id": r.id, "scope_type": r.scope_type, "scope_id": r.scope_id,
         "state": r.state, "enabled_modules": r.enabled_modules,
         "enabled_features": r.enabled_features,
         "pricing_environment": r.pricing_environment,
         "payment_environment": r.payment_environment,
         "effective_from": r.effective_from, "next_review_at": r.next_review_at,
         "reason": r.reason}
        for r in rows
    ]


@router.get("/admin/rollout/effective")
def effective_rollout(user_id: str | None = None,
                      current_user: User = Depends(require_super_admin),
                      db: Session = Depends(get_db)):
    return rollout.resolve_for_user(db, user_id or current_user.id)


@router.get("/admin/rollout/region-view")
def region_view(current_user: User = Depends(require_super_admin),
                db: Session = Depends(get_db)):
    try:
        return rollout.region_rollout_view(db, user_id=current_user.id)
    except RolloutError as e:
        _err(e)


@router.get("/admin/rollout/history")
def rollout_history(rollout_id: str | None = None,
                    current_user: User = Depends(require_super_admin),
                    db: Session = Depends(get_db)):
    return rollout.change_history(db, rollout_id=rollout_id)


@router.post("/admin/rollout",
             dependencies=[Depends(require_step_up("admin:rollout"))])
def upsert_rollout(payload: s.RolloutUpsert,
                   current_user: User = Depends(require_super_admin),
                   db: Session = Depends(get_db)):
    try:
        row = rollout.upsert_rollout(db, actor_id=current_user.id, **payload.model_dump())
    except RolloutError as e:
        _err(e)
    return {"id": row.id, "state": row.state, "scope_type": row.scope_type,
            "scope_id": row.scope_id}


@router.post("/admin/rollout/{rollout_id}/review",
             dependencies=[Depends(require_step_up("admin:rollout"))])
def review_rollout(rollout_id: str, current_user: User = Depends(require_super_admin),
                   db: Session = Depends(get_db)):
    try:
        row = rollout.mark_reviewed(db, rollout_id=rollout_id, actor_id=current_user.id)
    except RolloutError as e:
        _err(e)
    return {"id": row.id, "next_review_at": row.next_review_at}


@router.delete("/admin/rollout/{rollout_id}",
               dependencies=[Depends(require_step_up("admin:rollout"))])
def delete_rollout(rollout_id: str, payload: s.RolloutDelete,
                   current_user: User = Depends(require_super_admin),
                   db: Session = Depends(get_db)):
    try:
        row = rollout.soft_delete_rollout(
            db, rollout_id=rollout_id, actor_id=current_user.id, reason=payload.reason)
    except RolloutError as e:
        _err(e)
    return {"id": row.id, "state": row.state}


@router.post("/admin/rollout/system/review-cycle")
def rollout_review_cycle(current_user: User = Depends(require_super_admin),
                         db: Session = Depends(get_db)):
    return rollout.run_review_cycle(db)


# ============================================================================
# Kill switches — /admin/kill-switches
# ============================================================================

@router.get("/admin/kill-switches")
def list_kill_switches(current_user: User = Depends(require_super_admin),
                       db: Session = Depends(get_db)):
    return rollout.active_switches(db)


@router.post("/admin/kill-switches",
             dependencies=[Depends(require_step_up("admin:killswitch"))])
def activate_kill_switch(payload: s.KillSwitchActivate,
                         current_user: User = Depends(require_super_admin),
                         db: Session = Depends(get_db)):
    try:
        row = rollout.activate_kill_switch(db, actor_id=current_user.id,
                                          **payload.model_dump())
    except RolloutError as e:
        _err(e)
    return {"id": row.id, "target_type": row.target_type, "target_id": row.target_id,
            "is_active": row.is_active}


@router.post("/admin/kill-switches/{kill_switch_id}/release",
             dependencies=[Depends(require_step_up("admin:killswitch"))])
def deactivate_kill_switch(kill_switch_id: str, payload: s.KillSwitchDeactivate,
                           current_user: User = Depends(require_super_admin),
                           db: Session = Depends(get_db)):
    try:
        row = rollout.deactivate_kill_switch(
            db, kill_switch_id=kill_switch_id, actor_id=current_user.id,
            note=payload.note)
    except RolloutError as e:
        _err(e)
    return {"id": row.id, "is_active": row.is_active,
            "deactivated_at": row.deactivated_at}


# ============================================================================
# Encryption + secret storage
# ============================================================================

@router.get("/admin/encryption/keys")
def list_keys(current_user: User = Depends(require_super_admin),
              db: Session = Depends(get_db)):
    return {"keys": crypto.list_keys(db), "rotation_due": crypto.rotation_due(db)}


@router.post("/admin/encryption/rotate",
             dependencies=[Depends(require_step_up("admin:encryption"))])
def rotate_keys(current_user: User = Depends(require_super_admin),
                db: Session = Depends(get_db)):
    try:
        row = crypto.rotate_keys(db, actor_id=current_user.id)
    except EncryptionError as e:
        _err(e)
    return {"key_id": row.id, "version": row.key_version,
            "next_rotation_at": row.next_rotation_at}


@router.post("/admin/encryption/system/rotation-job")
def rotation_job(current_user: User = Depends(require_super_admin),
                 db: Session = Depends(get_db)):
    return crypto.run_rotation_job(db)


@router.post("/admin/encryption/secrets", status_code=201,
             dependencies=[Depends(require_step_up("admin:encryption"))])
def store_secret(payload: s.SecretStore, current_user: User = Depends(require_super_admin),
                 db: Session = Depends(get_db)):
    try:
        result = crypto.encrypt_secret(
            db, owner_type=payload.owner_type, owner_id=payload.owner_id,
            field_name=payload.field_name, plaintext=payload.plaintext,
            actor_id=current_user.id, store=True)
    except EncryptionError as e:
        _err(e)
    return {"secret_id": result["secret_id"], "algorithm": result["algorithm"],
            "masked_hint": result["masked_hint"]}


@router.get("/admin/encryption/secrets/{secret_id}")
def secret_status(secret_id: str, current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    try:
        return crypto.token_status(db, secret_id=secret_id)
    except EncryptionError as e:
        _err(e)


@router.post("/admin/encryption/secrets/{secret_id}/reveal",
             dependencies=[Depends(require_step_up("admin:encryption"))])
def reveal_secret(secret_id: str, purpose: str = Query("administrative-review"),
                  current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    from app.models.platform_admin import EncryptedSecret

    row = db.query(EncryptedSecret).filter(EncryptedSecret.id == secret_id).first()
    if not row:
        raise HTTPException(404, "Stored secret not found.")
    try:
        return crypto.decrypt_secret(
            db, secret_id=secret_id, ciphertext=row.ciphertext,
            encrypted_dek=row.encrypted_dek, actor_id=current_user.id,
            purpose=purpose, expected_key_id=row.key_id)
    except EncryptionError as e:
        _err(e)


@router.delete("/admin/encryption/secrets/{secret_id}",
               dependencies=[Depends(require_step_up("admin:encryption"))])
def revoke_secret(secret_id: str, payload: s.SecretRevoke,
                  current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    try:
        row = crypto.revoke_secret(db, secret_id=secret_id,
                                   actor_id=current_user.id, reason=payload.reason)
    except EncryptionError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


# ============================================================================
# Reports + exports
# ============================================================================

@router.get("/admin/analytics")
def system_analytics(request: Request,
                     days: int = Query(30, ge=1, le=365),
                     current_user: User = Depends(require_super_admin),
                     db: Session = Depends(get_db)):
    metrics = request.app.state.api_request_metrics
    return reporting.system_analytics(db, days=days, api_metrics=metrics)


@router.get("/admin/reports")
def list_reports(limit: int = Query(100, ge=1, le=500),
                 current_user: User = Depends(require_super_admin),
                 db: Session = Depends(get_db)):
    rows = reporting.list_reports(db, limit=limit)
    return [
        {"id": r.id, "report_type": r.report_type, "format": r.fmt,
         "status": r.status, "scheduled": r.scheduled,
         "next_run_at": r.next_run_at, "created_at": r.created_at}
        for r in rows
    ]


@router.post("/admin/reports", status_code=201)
def generate_report(payload: s.ReportRequest,
                    current_user: User = Depends(require_super_admin),
                    db: Session = Depends(get_db)):
    try:
        row = reporting.generate_report(db, actor_id=current_user.id,
                                        **payload.model_dump())
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "summary": row.result_summary}


@router.post("/admin/reports/system/run-scheduled")
def run_scheduled_reports(current_user: User = Depends(require_super_admin),
                          db: Session = Depends(get_db)):
    return {"generated": reporting.run_scheduled_reports(db)}


@router.post("/admin/exports", status_code=201)
def create_export(payload: s.ExportRequest,
                  current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    try:
        row = reporting.create_export(db, actor_id=current_user.id,
                                      **payload.model_dump())
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "record_count": row.record_count,
            "error": row.error}


@router.get("/admin/exports/{job_id}")
def export_payload(job_id: str, current_user: User = Depends(require_super_admin),
                   db: Session = Depends(get_db)):
    try:
        return reporting.export_payload(db, job_id=job_id)
    except PlatformAdminError as e:
        _err(e)


# ============================================================================
# Content moderation
# ============================================================================

@router.get("/admin/moderation")
def moderation_queue(status: str | None = "open", content_type: str | None = None,
                     limit: int = Query(100, ge=1, le=500),
                     current_user: User = Depends(require_super_admin),
                     db: Session = Depends(get_db)):
    rows = reporting.moderation_queue(db, status=status, content_type=content_type,
                                      limit=limit)
    return [
        {"id": r.id, "content_type": r.content_type, "content_id": r.content_id,
         "reason": r.reason, "status": r.status, "action": r.action,
         "created_at": r.created_at}
        for r in rows
    ]


@router.post("/admin/moderation", status_code=201)
def open_moderation_case(payload: s.ModerationCaseCreate,
                         current_user: User = Depends(require_super_admin),
                         db: Session = Depends(get_db)):
    try:
        row = reporting.open_moderation_case(
            db, content_type=payload.content_type, content_id=payload.content_id,
            reported_by=current_user.id, reason=payload.reason,
            evidence=payload.evidence)
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "status": row.status}


@router.post("/admin/moderation/{case_id}/decide",
             dependencies=[Depends(require_step_up("admin:moderation"))])
def decide_moderation_case(case_id: str, payload: s.ModerationCaseDecide,
                           current_user: User = Depends(require_super_admin),
                           db: Session = Depends(get_db)):
    try:
        row = reporting.decide_moderation_case(
            db, case_id=case_id, actor_id=current_user.id, action=payload.action,
            action_reason=payload.action_reason)
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "action": row.action}


@router.post("/admin/moderation/{case_id}/appeal")
def appeal_moderation_case(case_id: str, payload: s.ModerationCaseAppeal,
                           current_user: User = Depends(require_super_admin),
                           db: Session = Depends(get_db)):
    try:
        row = reporting.appeal_moderation_case(
            db, case_id=case_id, actor_id=current_user.id, reason=payload.reason)
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "appeal_status": row.appeal_status}


@router.post("/admin/moderation/{case_id}/appeal/decide",
             dependencies=[Depends(require_step_up("admin:moderation"))])
def decide_moderation_appeal(case_id: str, payload: s.ModerationCaseAppealDecide,
                             current_user: User = Depends(require_super_admin),
                             db: Session = Depends(get_db)):
    try:
        row = reporting.resolve_moderation_appeal(
            db, case_id=case_id, actor_id=current_user.id, outcome=payload.outcome,
            notes=payload.notes)
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "appeal_status": row.appeal_status}


# ============================================================================
# Incidents
# ============================================================================

@router.get("/admin/incidents")
def list_incidents(status: str | None = None, severity: str | None = None,
                   limit: int = Query(100, ge=1, le=500),
                   current_user: User = Depends(require_super_admin),
                   db: Session = Depends(get_db)):
    rows = reporting.list_incidents(db, status=status, severity=severity, limit=limit)
    return [
        {"id": r.id, "type": r.incident_type, "title": r.title,
         "severity": r.severity, "status": r.status, "detected_at": r.detected_at,
         "resolved_at": r.resolved_at}
        for r in rows
    ]


@router.post("/admin/incidents", status_code=201)
def open_incident(payload: s.IncidentCreate,
                  current_user: User = Depends(require_super_admin),
                  db: Session = Depends(get_db)):
    try:
        row = reporting.open_incident(db, actor_id=current_user.id,
                                      **payload.model_dump())
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "status": row.status, "severity": row.severity}


@router.post("/admin/incidents/{incident_id}/advance")
def advance_incident(incident_id: str, payload: s.IncidentAdvance,
                     current_user: User = Depends(require_super_admin),
                     db: Session = Depends(get_db)):
    try:
        row = reporting.advance_incident(
            db, incident_id=incident_id, actor_id=current_user.id,
            status=payload.status, note=payload.note, assigned_to=payload.assigned_to)
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "status": row.status,
            "response_actions": row.response_actions}


@router.post("/admin/incidents/{incident_id}/lessons")
def record_lessons(incident_id: str, payload: s.IncidentLessons,
                   current_user: User = Depends(require_super_admin),
                   db: Session = Depends(get_db)):
    try:
        row = reporting.record_lessons_learned(
            db, incident_id=incident_id, actor_id=current_user.id,
            lessons=payload.lessons)
    except PlatformAdminError as e:
        _err(e)
    return {"id": row.id, "lessons_learned": row.lessons_learned}
