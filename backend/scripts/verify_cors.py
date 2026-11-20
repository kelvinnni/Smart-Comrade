"""Verify CORS middleware is wired into the FastAPI app and answers preflight.

Run with the backend venv python from the backend/ directory:
    DATABASE_URL=sqlite+pysqlite:///:memory: ./venv/Scripts/python.exe scripts/verify_cors.py
"""
import os
import sys
import time

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

start = time.time()
from app.main import app  # noqa: E402
print("imported app.main in %.1fs" % (time.time() - start))

# 1) The CORSMiddleware must be present in the middleware stack.
from starlette.middleware.cors import CORSMiddleware  # noqa: E402

cors = None
for mw in app.user_middleware:
    if mw.cls is CORSMiddleware:
        cors = mw
        break
if cors is None:
    print("FAIL: CORSMiddleware not found in app.user_middleware")
    sys.exit(1)
print("OK: CORSMiddleware present; kwargs=%s" % cors.kwargs)

allowed = cors.kwargs.get("allow_origins", [])
print("allow_origins=%s" % allowed)
if "http://localhost:5173" not in allowed or "http://localhost:5174" not in allowed:
    print("FAIL: expected admin (5173) and external (5174) dev origins in allow_origins")
    sys.exit(1)

# 2) A real preflight request should get the CORS headers back.
from fastapi.testclient import TestClient  # noqa: E402  type: ignore

client = TestClient(app)
for origin in ("http://localhost:5173", "http://localhost:5174"):
    resp = client.options(
        "/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    acao = resp.headers.get("access-control-allow-origin")
    acam = resp.headers.get("access-control-allow-methods")
    print("OPTIONS /health origin=%s -> %s ACAO=%s ACAM=%s" % (origin, resp.status_code, acao, acam))
    if resp.status_code not in (200, 204):
        print("FAIL: preflight status %s" % resp.status_code)
        sys.exit(1)
    if acao != origin:
        print("FAIL: ACAO %r != origin %r" % (acao, origin))
        sys.exit(1)

print("CORS_OK")
