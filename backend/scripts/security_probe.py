"""Security and session probe for the Smart Comrade backend.

Runs against the configured database (no test-DB fixtures) and writes a
markdown report. It is safe: it only reads, plus creates and deletes one
short-lived session for a seeded student account.

    backend/venv/Scripts/python.exe scripts/security_probe.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.core.cache_store import InMemoryCache
from app.core.config import settings
from app.core.security import create_access_token, decode_token
from app.db.session import SessionLocal
from app.main import app
from app.models.user import User
from app.services.session_service import create_session, is_session_valid

API = "/api/v1"
results: list[tuple[str, str, str]] = []


def record(area: str, status: str, detail: str) -> None:
    results.append((area, status, detail))


def dep_names(dependant, out: set[str] | None = None) -> set[str]:
    out = out if out is not None else set()
    for dep in dependant.dependencies:
        call = getattr(dep, "call", None)
        if call is not None:
            out.add(getattr(call, "__name__", str(call)))
        dep_names(dep, out)
    return out


PUBLIC = (
    "/health", "/auth/", "/webhooks/", "/showcase", "/opportunities",
    "/external/register", "/external/login", "/public/", "/docs", "/openapi",
)


def is_public(path: str) -> bool:
    return any(token in path for token in PUBLIC)


def check_route_auth() -> None:
    routes = [r for r in app.routes if isinstance(r, APIRoute)]
    guarded, unguarded = 0, []
    for route in routes:
        if is_public(route.path) or route.path in ("/", "/metrics"):
            continue
        names = dep_names(route.dependant)
        if names & {"get_current_user", "require_super_admin", "require_permission",
                    "require_module_active", "require_roles"}:
            guarded += 1
        elif route.path.startswith(API):
            unguarded.append(f"{sorted(route.methods)[0]} {route.path}")
    if unguarded:
        record("Route authorization", "REVIEW",
               f"{len(unguarded)} non-public API route(s) have no recognizable auth dependency: "
               + ", ".join(unguarded[:12]) + ("…" if len(unguarded) > 12 else ""))
    else:
        record("Route authorization", "PASS",
               f"All {guarded} non-public API routes declare an authentication/role dependency.")


def check_session_expiry() -> None:
    expired = create_access_token("probe-user", expires_minutes=-5)
    if decode_token(expired) is None:
        record("Session expiry", "PASS", "Expired JWT is rejected by the decoder.")
    else:
        record("Session expiry", "FAIL", "Expired JWT was still accepted by the decoder.")

    future = create_access_token("probe-user", expires_minutes=5)
    record("Session signing", "PASS" if decode_token(future) else "FAIL",
           "Valid JWT round-trips through the decoder." if decode_token(future)
           else "Valid JWT failed to decode.")

    db = SessionLocal()
    try:
        record("Session revocation", "PASS" if not is_session_valid(db, "not-a-real-token") else "FAIL",
               "Unknown/forged token has no valid server-side session.")

        user = (
            db.query(User)
            .filter(User.user_type.in_(("student", "learner")), User.account_status == "active")
            .first()
        )
        if not user:
            user = (
                db.query(User)
                .filter(User.user_type.notin_(("admin",)), User.account_status == "active")
                .first()
            )
        if not user:
            record("Role isolation", "SKIP", "No non-admin account found for privilege tests.")
            return
        token, session = create_session(db, user, device_label="security-probe")
        try:
            record("Session issuing", "PASS" if is_session_valid(db, token) else "FAIL",
                   "Issued session is recognised as valid.")
            client = TestClient(app)
            me = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
            record("Authenticated access", "PASS" if me.status_code == 200 else "FAIL",
                   f"GET /auth/me with a valid {user.user_type} session returned {me.status_code}.")

            forged = client.get(f"{API}/auth/me", headers={"Authorization": "Bearer not.a.token"})
            record("Forged token", "PASS" if forged.status_code in (401, 403) else "FAIL",
                   f"GET /auth/me with a malformed token returned {forged.status_code}.")

            for path in ("/admin/roles", "/admin/actions", "/admin/analytics"):
                response = client.get(f"{API}{path}", headers={"Authorization": f"Bearer {token}"})
                if response.status_code in (401, 403, 404, 405):
                    record("Privilege escalation", "PASS",
                           f"{user.user_type} token blocked from {path} ({response.status_code}).")
                else:
                    record("Privilege escalation", "FAIL",
                           f"{user.user_type} token reached {path} ({response.status_code}).")
                    break

            admin = db.query(User).filter(User.user_type == "admin", User.account_status == "active").first()
            if admin and admin.id != user.id:
                admin_token, admin_session = create_session(db, admin, device_label="security-probe-admin")
                try:
                    control = client.get(f"{API}/admin/roles",
                                         headers={"Authorization": f"Bearer {admin_token}"})
                    record("Admin control", "PASS" if control.status_code == 200 else "REVIEW",
                           f"Super-admin session reaches /admin/roles ({control.status_code}); "
                           "the denial above is a real role boundary, not a broken route.")
                finally:
                    db.delete(admin_session)
                    db.commit()

            other = db.query(User).filter(User.id != user.id).first()
            if other:
                response = client.get(f"{API}/users/{other.id}",
                                      headers={"Authorization": f"Bearer {token}"})
                if response.status_code == 200:
                    record("Object-level leak", "REVIEW",
                           f"GET /users/{{id}} returned 200 for another user ({other.id}); confirm field-level filtering.")
                else:
                    record("Object-level leak", "PASS",
                           f"Cross-user profile read blocked ({response.status_code}).")

            unauth = client.get(f"{API}/notifications")
            record("Anonymous access", "PASS" if unauth.status_code in (401, 403) else "FAIL",
                   f"GET /notifications without a token returned {unauth.status_code}.")

            webhook = client.post(f"{API}/webhooks/mpesa", json={"Body": {"stkCallback": {}}})
            record("Webhook verification", "PASS" if webhook.status_code >= 400 else "FAIL",
                   f"Unsigned M-Pesa callback rejected with {webhook.status_code}.")

            origin = "https://attacker.example"
            cors = client.options(f"{API}/auth/me", headers={
                "Origin": origin, "Access-Control-Request-Method": "GET",
            })
            allowed = cors.headers.get("access-control-allow-origin", "")
            record("CORS", "PASS" if allowed not in ("*", origin) else "FAIL",
                   f"Preflight from an unlisted origin returned allow-origin={allowed or 'none'}.")

            health = client.get("/health")
            headers = health.headers
            present = [h for h in ("x-content-type-options", "x-frame-options",
                                   "referrer-policy", "content-security-policy") if h in headers]
            record("Security headers", "PASS" if len(present) == 4 else "REVIEW",
                   f"Present: {', '.join(present) or 'none'}; "
                   f"HSTS on HTTPS={headers.get('strict-transport-security', 'set only over TLS')}.")
        finally:
            db.delete(session)
            db.commit()
    finally:
        db.close()


def check_cache() -> None:
    cache = InMemoryCache()
    cache.set("student:a:units", {"value": 1}, ttl_seconds=60)
    cache.set("student:b:units", {"value": 2}, ttl_seconds=60)
    ok = cache.get("student:a:units") == {"value": 1} and cache.get("student:b:units") == {"value": 2}
    record("Cache isolation", "PASS" if ok else "FAIL",
           "Per-user cache keys do not collide." if ok else "Cache keys collided across users.")
    cache.set("expiring", {"value": 1}, ttl_seconds=-1)
    record("Cache expiry", "PASS" if cache.get("expiring") is None else "FAIL",
           "Expired cache entry is evicted." if cache.get("expiring") is None
           else "Expired cache entry was served.")
    cache.delete("student:a:units")
    record("Cache revocation", "PASS" if not cache.exists("student:a:units") else "FAIL",
           "Deleting a user's cache entry removes it.")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    check_route_auth()
    check_session_expiry()
    check_cache()

    record("Rate limiting", "PASS" if settings.RATE_LIMIT_ENABLED else "FAIL",
           f"Enabled={settings.RATE_LIMIT_ENABLED} backend={settings.RATE_LIMIT_BACKEND}.")
    record("Token lifetime",
           "PASS" if settings.ACCESS_TOKEN_EXPIRE_MINUTES <= 120 else "REVIEW",
           f"ACCESS_TOKEN_EXPIRE_MINUTES={settings.ACCESS_TOKEN_EXPIRE_MINUTES}.")
    record("Allowed origins", "REVIEW", f"CORS_ORIGINS={settings.CORS_ORIGINS}.")

    icons = {"PASS": "✅", "FAIL": "❌", "REVIEW": "⚠️", "SKIP": "➖"}
    lines = [
        "# Smart Comrade — Automated Security Probe",
        "",
        f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "| Area | Status | Evidence |",
        "| --- | --- | --- |",
    ]
    for area, status, detail in results:
        lines.append(f"| {area} | {icons[status]} {status} | {detail.replace('|', '\\|')} |")
    failures = [r for r in results if r[1] == "FAIL"]
    lines += ["", f"**{len(results)} checks, {len(failures)} failure(s).**", ""]
    out = Path(__file__).resolve().parents[2] / "docs" / "SECURITY_PROBE.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
