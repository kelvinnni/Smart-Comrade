"""
Module 014 — controlled regional rollout and kill switches.

``RolloutConfig`` ties a rollout state to a scope (region, county,
institution or user) and becomes the single source of truth for what a
user in that scope can see and do. The Super Administrator controls all
transitions; Regional Admins can read their own scope but not change it.

Kill switches disable a module, feature, region or institution instantly,
without a deployment, and are enforced at the dependency layer.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.academic import Institution, School, Course, Unit, County, Region
from app.models.role import Role, UserRole
from app.models.platform_admin import (
    CONFIG_REVIEW_DAYS, KILL_SWITCH_SCOPES, ROLLOUT_SCOPES, ROLLOUT_STATES,
    KillSwitch, RolloutChangeLog, RolloutConfig,
)
from app.services import platform_notification_service as pnotify
from app.services.role_service import resolve_user_permissions


class RolloutError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _roles(db: Session, user_id: str) -> set[str]:
    roles, _ = resolve_user_permissions(db, user_id)
    return set(roles or [])


def _assert_super_admin(db: Session, user_id: str) -> None:
    if "super_admin" not in _roles(db, user_id):
        pnotify.security_notify(
            db, event_key="security.unauthorised_rollout_attempt",
            subject="Unauthorised rollout change attempt",
            body=f"User {user_id} attempted a rollout transition.",
            severity="critical", detail={"user_id": user_id})
        raise RolloutError("Super Administrator access required.", 403)


# ============================================================================
# Rollout configuration
# ============================================================================

def upsert_rollout(
    db: Session, *, actor_id: str, state: str, scope_type: str = "global",
    scope_id: str | None = None, enabled_modules: list | None = None,
    enabled_features: list | None = None, disabled_features: list | None = None,
    pricing_environment: str = "production",
    payment_environment: str = "production",
    effective_from: datetime | None = None, reason: str | None = None,
) -> RolloutConfig:
    _assert_super_admin(db, actor_id)
    if state not in ROLLOUT_STATES:
        raise RolloutError(f"Unknown rollout state '{state}'.", 400)
    if scope_type not in ROLLOUT_SCOPES:
        raise RolloutError(f"Unknown scope type '{scope_type}'.", 400)
    if scope_type != "global" and not scope_id:
        raise RolloutError("A scope id is required for a non-global rollout.", 400)
    if not reason or len(reason.strip()) < 5:
        raise RolloutError("A reason is required for every rollout change.", 400)

    row = _lookup(db, scope_type=scope_type, scope_id=scope_id)
    old_state = row.state if row else None

    if row:
        row.state = state
        row.enabled_modules = enabled_modules if enabled_modules is not None else row.enabled_modules
        row.enabled_features = enabled_features if enabled_features is not None else row.enabled_features
        row.disabled_features = disabled_features if disabled_features is not None else row.disabled_features
        row.pricing_environment = pricing_environment
        row.payment_environment = payment_environment
        row.effective_from = effective_from or row.effective_from
        row.reason = reason
        row.last_reviewed_at = _now()
        row.next_review_at = _now() + timedelta(days=CONFIG_REVIEW_DAYS)
    else:
        row = RolloutConfig(
            scope_type=scope_type, scope_id=scope_id, state=state,
            enabled_modules=enabled_modules or [], enabled_features=enabled_features or [],
            disabled_features=disabled_features or [],
            pricing_environment=pricing_environment,
            payment_environment=payment_environment,
            effective_from=effective_from or _now(), reason=reason,
            created_by=actor_id, last_reviewed_at=_now(),
            next_review_at=_now() + timedelta(days=CONFIG_REVIEW_DAYS),
        )
        db.add(row)
        db.flush()

    db.add(RolloutChangeLog(
        rollout_config_id=row.id, scope_type=scope_type, scope_id=scope_id,
        old_state=old_state, new_state=state, reason=reason, changed_by=actor_id,
        detail={"enabled_modules": row.enabled_modules,
                "enabled_features": row.enabled_features},
    ))
    db.commit()
    db.refresh(row)

    _audit(db, actor_id=actor_id, action="rollout.changed", row=row,
           old=old_state, new=state, reason=reason)
    pnotify.security_notify(
        db, event_key="security.rollout_changed",
        subject=f"Rollout state changed to '{state}'",
        body=f"Scope: {scope_type} {scope_id or '(global)'}. Reason: {reason}",
        severity="critical" if state in ("general", "paused", "disabled") else "high",
        detail={"rollout_id": row.id, "old_state": old_state, "new_state": state})
    return row


def soft_delete_rollout(
    db: Session, *, rollout_id: str, actor_id: str, reason: str,
) -> RolloutConfig:
    _assert_super_admin(db, actor_id)
    row = _require(db, rollout_id)
    row.deleted_at = _now()
    row.deleted_by = actor_id
    row.delete_reason = reason
    row.state = "disabled"
    db.commit()
    db.refresh(row)
    return row


def mark_reviewed(db: Session, *, rollout_id: str, actor_id: str) -> RolloutConfig:
    _assert_super_admin(db, actor_id)
    row = _require(db, rollout_id)
    row.last_reviewed_at = _now()
    row.next_review_at = _now() + timedelta(days=CONFIG_REVIEW_DAYS)
    db.commit()
    db.refresh(row)
    return row


def list_rollouts(
    db: Session, *, scope_type: str | None = None, state: str | None = None,
    include_deleted: bool = False,
) -> list[RolloutConfig]:
    q = db.query(RolloutConfig)
    if scope_type:
        q = q.filter(RolloutConfig.scope_type == scope_type)
    if state:
        q = q.filter(RolloutConfig.state == state)
    if not include_deleted:
        q = q.filter(RolloutConfig.deleted_at.is_(None))
    return q.order_by(RolloutConfig.created_at.desc()).all()


def change_history(db: Session, *, rollout_id: str | None = None) -> list[dict]:
    q = db.query(RolloutChangeLog)
    if rollout_id:
        q = q.filter(RolloutChangeLog.rollout_config_id == rollout_id)
    rows = q.order_by(RolloutChangeLog.created_at.desc()).limit(200).all()
    return [
        {"id": r.id, "scope_type": r.scope_type, "scope_id": r.scope_id,
         "old_state": r.old_state, "new_state": r.new_state, "reason": r.reason,
         "changed_by": r.changed_by, "at": r.created_at}
        for r in rows
    ]


# ============================================================================
# Effective rollout resolution (used by dependency / middleware)
# ============================================================================

SCOPE_PRECEDENCE = ("user", "institution", "county", "region", "global")


def resolve_effective(db: Session, *, user_scope: dict | None = None) -> dict:
    """
    Most specific matching rollout config wins: user → institution →
    county → region → global.
    """
    user_scope = user_scope or {}
    for scope_type in SCOPE_PRECEDENCE:
        scope_id = user_scope.get(f"{scope_type}_id")
        if scope_type == "global":
            row = _lookup(db, scope_type="global", scope_id=None)
        elif scope_id:
            row = _lookup(db, scope_type=scope_type, scope_id=scope_id)
        else:
            row = None
        if row and row.deleted_at is None:
            return _effective_view(row)
    return {
        "scope_type": "default", "scope_id": None, "state": "general",
        "enabled_modules": None, "enabled_features": None,
        "disabled_features": [], "pricing_environment": "production",
        "payment_environment": "production", "source": "platform_default",
    }


def resolve_for_user(db: Session, user_id: str) -> dict:
    user_scope = {"user_id": user_id}
    roles = _roles(db, user_id)
    if roles & {"super_admin", "platform_admin"}:
        return {
            "scope_type": "administrator", "scope_id": user_id, "state": "general",
            "enabled_modules": None, "enabled_features": None,
            "disabled_features": [], "pricing_environment": "production",
            "payment_environment": "production", "source": "administrator_bypass",
        }

    from app.models.user import User

    user = db.query(User).filter(User.id == user_id).first()
    if user and getattr(user, "institution_id", None):
        user_scope["institution_id"] = user.institution_id
        inst = db.query(Institution).filter(
            Institution.id == user.institution_id).first()
        if inst and getattr(inst, "county_id", None):
            user_scope["county_id"] = inst.county_id
            try:
                from app.models.academic import County

                county = db.query(County).filter(County.id == inst.county_id).first()
                if county and getattr(county, "region_id", None):
                    user_scope["region_id"] = county.region_id
            except Exception:
                pass
    return resolve_effective(db, user_scope=user_scope)


def module_enabled(db: Session, user_id: str, module: str) -> bool:
    effective = resolve_for_user(db, user_id)
    if kill_switch_active(db, target_type="module", target_id=module):
        return False
    state = effective.get("state")
    if state in ("disabled", "paused"):
        return False
    if state == "internal" and effective.get("source") != "administrator_bypass":
        return False
    enabled = effective.get("enabled_modules")
    if enabled is None:
        return True
    return module in enabled


def feature_enabled(db: Session, user_id: str, feature: str) -> bool:
    if kill_switch_active(db, target_type="feature", target_id=feature):
        return False
    effective = resolve_for_user(db, user_id)
    if feature in (effective.get("disabled_features") or []):
        return False
    enabled = effective.get("enabled_features")
    return True if enabled is None else feature in enabled


def review_due(db: Session) -> list[dict]:
    now = _now()
    rows = (
        db.query(RolloutConfig)
        .filter(
            RolloutConfig.deleted_at.is_(None),
            RolloutConfig.next_review_at.isnot(None),
            RolloutConfig.next_review_at <= now,
        )
        .all()
    )
    return [
        {"id": r.id, "scope_type": r.scope_type, "scope_id": r.scope_id,
         "state": r.state, "next_review_at": r.next_review_at}
        for r in rows
    ]


def run_review_cycle(db: Session) -> dict:
    due = review_due(db)
    if due:
        pnotify.security_notify(
            db, event_key="security.config_review_due",
            subject=f"{len(due)} rollout configuration(s) due for review",
            body="The 30-day rollout review cycle has elapsed.",
            severity="warning", detail={"count": len(due), "rollouts": due})
    return {"review_due": len(due)}


# ============================================================================
# Kill switches
# ============================================================================

def activate_kill_switch(
    db: Session, *, actor_id: str, target_type: str, target_id: str,
    reason: str, severity: str = "critical", scope_type: str | None = None,
    scope_id: str | None = None,
) -> KillSwitch:
    _assert_super_admin(db, actor_id)
    if target_type not in KILL_SWITCH_SCOPES:
        raise RolloutError(f"Unknown kill switch target '{target_type}'.", 400)
    if not reason or len(reason.strip()) < 5:
        raise RolloutError("A reason is required to activate a kill switch.", 400)

    existing = db.query(KillSwitch).filter(
        KillSwitch.target_type == target_type,
        KillSwitch.target_id == target_id,
        KillSwitch.is_active.is_(True),
    ).first()
    if existing:
        return existing

    row = KillSwitch(
        target_type=target_type, target_id=target_id, scope_type=scope_type,
        scope_id=scope_id, reason=reason, severity=severity, is_active=True,
        activated_by=actor_id, activated_at=_now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    _audit(db, actor_id=actor_id, action="kill_switch.activated", row=None,
           target_type=target_type, target_id=target_id, reason=reason)
    pnotify.security_notify(
        db, event_key="security.kill_switch_activated",
        subject=f"Kill switch activated: {target_type} {target_id}",
        body=reason, severity=severity,
        detail={"kill_switch_id": row.id, "target_type": target_type,
                "target_id": target_id})
    return row


def deactivate_kill_switch(
    db: Session, *, kill_switch_id: str, actor_id: str, note: str | None = None,
) -> KillSwitch:
    _assert_super_admin(db, actor_id)
    row = db.query(KillSwitch).filter(KillSwitch.id == kill_switch_id).first()
    if not row:
        raise RolloutError("Kill switch not found.", 404)
    row.is_active = False
    row.deactivated_by = actor_id
    row.deactivated_at = _now()
    row.deactivation_note = note
    db.commit()
    db.refresh(row)

    pnotify.security_notify(
        db, event_key="security.kill_switch_released",
        subject=f"Kill switch released: {row.target_type} {row.target_id}",
        body=note or "Normal operation resumed.",
        severity="warning", detail={"kill_switch_id": row.id})
    return row


def kill_switch_active(
    db: Session, *, target_type: str, target_id: str,
    scope_type: str | None = None, scope_id: str | None = None,
) -> bool:
    q = db.query(KillSwitch).filter(
        KillSwitch.target_type == target_type,
        KillSwitch.target_id == target_id,
        KillSwitch.is_active.is_(True),
    )
    if scope_type:
        q = q.filter(KillSwitch.scope_type == scope_type)
    if scope_id:
        q = q.filter(KillSwitch.scope_id == scope_id)
    return q.first() is not None


def active_switches(db: Session) -> list[dict]:
    rows = db.query(KillSwitch).filter(KillSwitch.is_active.is_(True)).all()
    return [
        {"id": r.id, "target_type": r.target_type, "target_id": r.target_id,
         "scope_type": r.scope_type, "scope_id": r.scope_id, "severity": r.severity,
         "reason": r.reason, "activated_at": r.activated_at,
         "activated_by": r.activated_by}
        for r in rows
    ]


def region_rollout_view(db: Session, *, user_id: str) -> dict:
    """Return rollout status and active controls within the actor's jurisdiction."""
    role_codes = _roles(db, user_id)
    if "super_admin" in role_codes:
        return {
            "effective": resolve_for_user(db, user_id),
            "kill_switches": active_switches(db),
            "can_change": True,
            "jurisdiction": {"scope_type": "global", "scope_id": None},
        }

    permitted = role_codes & {"regional_admin", "county_admin", "institution_admin"}
    if not permitted:
        raise RolloutError("Administrative access required.", 403)
    now = _now()
    assignments = (
        db.query(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user_id, UserRole.status == "active",
                Role.code.in_(permitted))
        .all()
    )
    assignments = [a for a in assignments if a.end_date is None or a.end_date > now]
    assignment = next((a for code in ("regional_admin", "county_admin", "institution_admin")
                       for a in assignments if a.role and a.role.code == code
                       and a.jurisdiction_id), None)
    if not assignment:
        raise RolloutError("An assigned administrative jurisdiction is required.", 403)

    scope_type = assignment.jurisdiction_type
    scope_id = assignment.jurisdiction_id
    scope_ids = {scope_type: {scope_id}}
    user_scope = {f"{scope_type}_id": scope_id}
    label = None
    if scope_type == "region":
        region = db.query(Region).filter(Region.id == scope_id).first()
        if not region:
            raise RolloutError("Assigned region was not found.", 403)
        label = region.name
        county_ids = [c.id for c in db.query(County.id).filter(County.region_id == scope_id).all()]
        scope_ids["county"] = set(county_ids)
    elif scope_type == "county":
        county = db.query(County).filter(County.id == scope_id).first()
        if not county:
            raise RolloutError("Assigned county was not found.", 403)
        label = county.name
        user_scope["county_id"] = scope_id
        if county.region_id:
            user_scope["region_id"] = county.region_id
    elif scope_type == "institution":
        institution = db.query(Institution).filter(Institution.id == scope_id).first()
        if not institution:
            raise RolloutError("Assigned institution was not found.", 403)
        label = institution.name
        user_scope["institution_id"] = scope_id
        if institution.county_id:
            user_scope["county_id"] = institution.county_id
            county = db.query(County).filter(County.id == institution.county_id).first()
            if county and county.region_id:
                user_scope["region_id"] = county.region_id
    else:
        raise RolloutError("Unsupported administrative jurisdiction.", 403)

    rows = db.query(KillSwitch).filter(KillSwitch.is_active.is_(True)).all()
    visible_switches = [
        {"id": r.id, "target_type": r.target_type, "target_id": r.target_id,
         "scope_type": r.scope_type, "scope_id": r.scope_id, "severity": r.severity,
         "reason": r.reason, "activated_at": r.activated_at,
         "activated_by": r.activated_by}
        for r in rows
        if r.scope_type in (None, "global")
        or (r.scope_type in scope_ids and r.scope_id in scope_ids[r.scope_type])
    ]
    return {
        "effective": resolve_effective(db, user_scope=user_scope),
        "kill_switches": visible_switches,
        "can_change": False,
        "jurisdiction": {"scope_type": scope_type, "scope_id": scope_id, "name": label},
    }


# ============================================================================
# Helpers
# ============================================================================

def _lookup(
    db: Session, *, scope_type: str, scope_id: str | None,
) -> RolloutConfig | None:
    q = db.query(RolloutConfig).filter(
        RolloutConfig.scope_type == scope_type,
        RolloutConfig.deleted_at.is_(None),
    )
    if scope_id:
        return q.filter(RolloutConfig.scope_id == scope_id).first()
    return q.filter(RolloutConfig.scope_id.is_(None)).first()


def _require(db: Session, rollout_id: str) -> RolloutConfig:
    row = db.query(RolloutConfig).filter(RolloutConfig.id == rollout_id).first()
    if not row:
        raise RolloutError("Rollout configuration not found.", 404)
    return row


def _effective_view(row: RolloutConfig) -> dict:
    return {
        "scope_type": row.scope_type,
        "scope_id": row.scope_id,
        "state": row.state,
        "enabled_modules": row.enabled_modules,
        "enabled_features": row.enabled_features,
        "disabled_features": row.disabled_features or [],
        "pricing_environment": row.pricing_environment,
        "payment_environment": row.payment_environment,
        "source": "rollout_config",
        "rollout_id": row.id,
    }


def _audit(
    db: Session, *, actor_id: str, action: str, row: RolloutConfig | None,
    old: str | None = None, new: str | None = None, reason: str | None = None,
    target_type: str | None = None, target_id: str | None = None,
) -> None:
    from app.services.admin_audit_service import log_admin_action

    log_admin_action(
        db, actor_id=actor_id, action=action,
        target_type=target_type or "rollout_config",
        target_id=target_id or (row.id if row else None),
        old_value=old, new_value=new, reason=reason,
    )
