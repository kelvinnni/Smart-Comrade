# syntax=docker/dockerfile:1.7
###############################################################################
# Smart Comrade — API container image
#
# Two stages:
#   builder : compiles wheels / installs the Python dependency tree into
#             /opt/venv (needs build-essential + libpq-dev headers)
#   runtime : slim image carrying only /opt/venv + application source,
#             running as a non-root, no-login user (uid/gid 1001)
#
# Build (from the repository root):
#   docker build -t registry.gitlab.com/nou254/smart_comrade/api:dev -f backend/Dockerfile backend/
#
# Run:
#   docker run --rm -p 8000:8000 --env-file backend/.env \
#     registry.gitlab.com/nou254/smart_comrade/api:dev
###############################################################################

# ============================================================================
# Stage 1 — builder
# ============================================================================
FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_CACHE_DIR=/root/.cache/pip \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./

# A virtualenv keeps the dependency tree in one predictable, copyable path.
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m venv /opt/venv \
 && /opt/venv/bin/python -m pip install --upgrade pip setuptools wheel \
 && /opt/venv/bin/pip install -r requirements.txt

# ============================================================================
# Stage 2 — runtime
# ============================================================================
FROM python:3.12-slim AS runtime

# OCR is an optional capability (OCR_PROVIDER=auto|ai|groq|tesseract). Set to
# "false" to build a smaller image when OCR text extraction is not required.
ARG INSTALL_OCR=true

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/opt/venv/bin:$PATH" \
    APP_HOME=/app \
    TESSERACT_CMD=/usr/bin/tesseract

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        libpq5 \
        $( [ "$INSTALL_OCR" = "true" ] && echo tesseract-ocr ) \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 1001 app \
 && useradd --system --uid 1001 --gid app --home-dir /app --shell /usr/sbin/nologin app

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app

# Only the artefacts the API needs at runtime are copied in.
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app alembic ./alembic
COPY --chown=app:app app ./app
COPY --chown=app:app scripts ./scripts

# Local upload/log scratch space. In production STORAGE_BACKEND=s3 is used and
# these paths are backed by an emptyDir; the directory must still exist so a
# misconfigured deployment fails loudly instead of crashing on import.
RUN mkdir -p /app/uploads /app/logs \
 && chmod +x /app/scripts/docker-entrypoint.sh \
 && chown -R app:app /app

USER app

EXPOSE 8000

# FastAPI /health — see app/main.py.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD ["python", "-c", "import sys, httpx; r = httpx.get('http://127.0.0.1:8000/health', timeout=4); sys.exit(0 if r.status_code == 200 else 1)"]

ENTRYPOINT ["/app/scripts/docker-entrypoint.sh"]

# --proxy-headers + --forwarded-allow-ips makes uvicorn honour X-Forwarded-*
# from the ingress controller, so request.client.host (and therefore the
# IP-keyed rate-limit rules) sees the real client address. Only safe because
# a NetworkPolicy restricts :8000 to the ingress namespace. --no-server-header
# removes the `Server: uvicorn` banner from responses.
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--proxy-headers", \
     "--forwarded-allow-ips", "*", \
     "--no-server-header"]
