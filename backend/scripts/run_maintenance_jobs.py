"""
Smart Comrade — maintenance / scheduler runner.

Drives the scheduler-facing endpoints that the platform exposes for cron-style
work. Two groups exist:

  scheduler  (default) — the endpoints that carry no authentication because
              they are only reachable from inside the cluster. The Ingress in
              k8s/06-ingress.yaml returns 403 for every `**/system/**` path and
              for the two reminder endpoints, so these are *not* part of the
              public API surface.

  admin      (opt-in)  — operator jobs under /admin/**/system/*. They are
              protected by `get_current_user` only, so they need a real bearer
              token belonging to an account allowed to run them.

Usage
-----
    # defaults to http://127.0.0.1:8000
    python scripts/run_maintenance_jobs.py

    # inside the cluster (the CronJob does this)
    MAINTENANCE_BASE_URL=http://smart-comrade-api-service.smart-comrade.svc.cluster.local \
        python scripts/run_maintenance_jobs.py

    # include operator jobs (requires a bearer token)
    MAINTENANCE_ADMIN_TOKEN=<jwt> python scripts/run_maintenance_jobs.py --include-admin

    # see what would run, without calling anything
    python scripts/run_maintenance_jobs.py --dry-run

Options
-------
  --base-url URL       override MAINTENANCE_BASE_URL
  --timeout SECONDS    per-request timeout (default 60)
  --include-admin      also run the authenticated /admin/**/system/* jobs
  --dry-run            print the plan and exit 0
  --json               emit a machine-readable summary

Exit code is 0 only when every attempted job returned a 2xx status. A partial
failure (some jobs failed) exits 1, so a CronJob run is marked failed and shows
up in `kubectl get jobs`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

try:
    import httpx
except ImportError:  # pragma: no cover
    print("httpx is required: pip install httpx", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------------------
# Job catalogue
# ---------------------------------------------------------------------------
# (label, method, path) — paths are as registered in app/main.py.
SCHEDULER_JOBS: list[tuple[str, str, str]] = [
    ("events.expire_stale",         "POST", "/events/expire-stale"),
    ("notifications.expire_stale",  "POST", "/notifications/expire-stale"),
    ("external.expire_engagement_requests", "POST", "/engagement-requests/system/expire"),
    ("external.expire_reverifications",     "POST", "/external/system/expire-reverifications"),
    ("external.expire_opportunities",       "POST", "/opportunities/system/expire"),
    ("productivity.notify_overdue_missed_classes",
     "POST", "/productivity/missed-classes/system/notify-overdue"),
    ("productivity.dispatch_reminders",     "POST", "/productivity/reminders/dispatch"),
    ("productivity.expire_stale_ai_allowances",
     "POST", "/ai/allowance/expire-stale"),
]

ADMIN_JOBS: list[tuple[str, str, str]] = [
    ("admin.encryption.rotation_job",       "POST", "/admin/encryption/system/rotation-job"),
    ("admin.rollout.review_cycle",          "POST", "/admin/rollout/system/review-cycle"),
    ("admin.financial.check_sandbox",       "POST", "/admin/financial/environments/system/check-sandbox"),
    ("admin.financial.environment_reviews", "POST", "/admin/financial/environments/system/review-cycle"),
    ("admin.financial.activate_due_fees",   "POST", "/admin/financial/fees/system/activate-due"),
    ("admin.financial.review_due_fees",     "POST", "/admin/financial/fees/system/review-due"),
    ("admin.idempotency.cleanup",           "POST", "/admin/financial/idempotency/system/cleanup"),
    ("admin.reports.run_scheduled",         "POST", "/admin/reports/system/run-scheduled"),
]

HEALTH_PATH = "/health"


def _summarise(resp: httpx.Response):
    try:
        body = resp.json()
    except Exception:
        text = (resp.text or "").strip()
        return text[:200] if text else None
    if isinstance(body, dict):
        for key in ("queued", "expired", "dispatched", "sent", "processed",
                    "notified", "rotated", "flagged", "cleared", "status", "detail"):
            if key in body:
                return {k: body[k] for k in ("status", "detail") if k in body} or {key: body[key]}
    return None


def run(base_url: str, timeout: float, include_admin: bool, dry_run: bool,
        as_json: bool) -> int:
    base = base_url.rstrip("/")
    jobs = list(SCHEDULER_JOBS) + (list(ADMIN_JOBS) if include_admin else [])
    headers = {"user-agent": "smart-comrade-maintenance/1.0", "accept": "application/json"}
    admin_token = os.environ.get("MAINTENANCE_ADMIN_TOKEN")

    if include_admin and not admin_token:
        print("--include-admin requires MAINTENANCE_ADMIN_TOKEN to be set.",
              file=sys.stderr)
        return 2

    plan = [{"job": label, "method": m, "url": base + path} for label, m, path in jobs]

    if dry_run:
        print("maintenance plan (dry run):")
        print(f"  health: GET {base}{HEALTH_PATH}")
        for item in plan:
            print(f"  {item['job']}: {item['method']} {item['url']}")
        if as_json:
            print(json.dumps({"dry_run": True, "jobs": plan}, indent=2))
        return 0

    results: list[dict] = []
    failures = 0

    with httpx.Client(timeout=timeout, follow_redirects=False) as client:
        # 1. Health gate — do not pump jobs into an unhealthy deployment.
        health_status: int | None = None
        try:
            health = client.get(base + HEALTH_PATH)
            health_status = health.status_code
            health_ok = health.status_code == 200
            health_body = _summarise(health)
        except Exception as exc:
            health_ok, health_body = False, str(exc)
        results.append({"job": "health", "status": health_status,
                        "ok": health_ok, "detail": health_body})
        print(f"[{'ok ' if health_ok else 'FAIL'}] GET {HEALTH_PATH} -> {health_body}")

        if not health_ok:
            print("health check failed; skipping maintenance jobs", file=sys.stderr)
            if as_json:
                print(json.dumps({"results": results}, indent=2))
            return 1

        # 2. Jobs.
        for label, method, path in jobs:
            req_headers = dict(headers)
            if path.startswith("/admin/") and admin_token:
                req_headers["authorization"] = f"Bearer {admin_token}"
            started = time.perf_counter()
            try:
                resp = client.request(method, base + path, headers=req_headers, json={})
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                ok = 200 <= resp.status_code < 300
                detail = _summarise(resp)
            except Exception as exc:
                elapsed_ms, ok, detail = int((time.perf_counter() - started) * 1000), False, str(exc)
            if not ok:
                failures += 1
            results.append({"job": label, "method": method, "path": path,
                            "ok": ok, "ms": elapsed_ms, "detail": detail})
            print(f"[{'ok ' if ok else 'FAIL'}] {method} {path} ({elapsed_ms}ms) -> {detail}")

    ran = len(results) - 1
    print(f"\nmaintenance complete: {ran - failures}/{ran} jobs succeeded")
    if as_json:
        print(json.dumps({"health": results[0], "results": results[1:],
                          "failed": failures}, indent=2, default=str))
    return 0 if failures == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smart Comrade maintenance runner")
    parser.add_argument("--base-url", default=os.environ.get(
        "MAINTENANCE_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--timeout", type=float,
                        default=float(os.environ.get("MAINTENANCE_TIMEOUT", "60")))
    parser.add_argument("--include-admin", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    return run(args.base_url, args.timeout, args.include_admin, args.dry_run, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
