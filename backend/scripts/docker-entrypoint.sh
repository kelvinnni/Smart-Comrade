#!/usr/bin/env sh
# =============================================================================
# Smart Comrade — container entrypoint
#
# Responsibilities:
#   1. Optionally wait for PostgreSQL to accept connections
#      (WAIT_FOR_DB=true, default true).
#   2. Optionally run `alembic upgrade head` (RUN_MIGRATIONS=true, default
#      false). Kubernetes uses a dedicated migration Job instead, so that the
#      schema is migrated exactly once per release rather than once per pod.
#   3. exec the container command so uvicorn receives SIGTERM directly and
#      shuts down gracefully.
# =============================================================================
set -eu

log() { printf '[entrypoint] %s\n' "$*"; }

WAIT_FOR_DB="${WAIT_FOR_DB:-true}"
RUN_MIGRATIONS="${RUN_MIGRATIONS:-false}"
DB_WAIT_TIMEOUT="${DB_WAIT_TIMEOUT:-60}"

if [ "$WAIT_FOR_DB" = "true" ]; then
    log "waiting for PostgreSQL (timeout ${DB_WAIT_TIMEOUT}s)"
    python - "$DB_WAIT_TIMEOUT" <<'PY'
import os, sys, time

timeout = int(sys.argv[1])
url = os.environ.get("DATABASE_URL")
if not url:
    print("[entrypoint] DATABASE_URL is not set; skipping database wait.")
    sys.exit(0)

try:
    import psycopg2
except Exception as exc:  # pragma: no cover - defensive
    print(f"[entrypoint] psycopg2 unavailable ({exc}); skipping database wait.")
    sys.exit(0)

deadline = time.time() + timeout
while True:
    try:
        conn = psycopg2.connect(url, connect_timeout=3)
        conn.close()
        print("[entrypoint] database is reachable.")
        break
    except Exception as exc:
        if time.time() >= deadline:
            print(f"[entrypoint] database not reachable within {timeout}s: {exc}")
            sys.exit(1)
        time.sleep(2)
PY
fi

if [ "$RUN_MIGRATIONS" = "true" ]; then
    log "applying alembic migrations (alembic upgrade head)"
    alembic upgrade head
    log "migrations applied"
fi

log "starting: $*"
exec "$@"
