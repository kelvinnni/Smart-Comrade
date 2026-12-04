from collections import Counter
from datetime import datetime, timedelta, timezone
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import build_module_router
from app.core.config import settings
from app.services.institution_branding_service import branding_root

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    version="1.0.0",
    description=(
        "Smart Comrade platform API. Canonical paths live under /api/v1; "
        "unversioned paths remain as deprecated aliases for existing clients."
    ),
)
app.state.api_request_metrics = {
    "total": 0,
    "by_status": Counter(),
    "by_method": Counter(),
    "by_route": Counter(),
    "by_minute": Counter(),
    "total_latency_ms": 0.0,
}


@app.middleware("http")
async def collect_api_request_metrics(request: Request, call_next):
    started = perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        metrics = request.app.state.api_request_metrics
        route = request.scope.get("route")
        route_name = getattr(route, "path", None) or "unmatched"
        metrics["total"] += 1
        metrics["by_status"][str(status_code)] += 1
        metrics["by_method"][request.method] += 1
        metrics["by_route"][route_name] += 1
        metrics["total_latency_ms"] += (perf_counter() - started) * 1000
        now = datetime.now(timezone.utc)
        minute = now.strftime("%Y-%m-%d %H:%M")
        metrics["by_minute"][minute] += 1
        cutoff = (now - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M")
        for key in list(metrics["by_minute"]):
            if key < cutoff:
                del metrics["by_minute"][key]


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    path = request.url.path
    # Swagger/ReDoc load assets from a CDN, so the strict API policy is not
    # applied to the documentation pages.
    if not (path.startswith("/docs") or path.startswith("/redoc") or path == "/openapi.json"):
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
        )
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
    if scheme == "https":
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


# The admin and external PWAs are deployed on their own subdomains, so every
# API call from them is cross-origin. Origins are configured (comma-separated)
# via CORS_ORIGINS.
_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    # The Flutter web dev server picks a random port on every run, so local
    # development origins are matched by pattern rather than an exact list.
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# One module composition, mounted twice:
#   /api/v1 — canonical, versioned surface used by the Flutter app and PWA.
#   /       — deprecated aliases so existing integrations keep working.
_modules = build_module_router()
app.include_router(_modules, prefix="/api/v1")
app.include_router(_modules)

# Public institution emblems only. Student timetable uploads stay private.
app.mount(
    "/branding",
    StaticFiles(directory=str(branding_root())),
    name="institution-branding",
)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "api_version": "v1",
    }
