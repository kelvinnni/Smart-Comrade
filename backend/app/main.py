from fastapi import Depends, FastAPI

from app.api import (
    auth, admin_roles, academic, group, admin, upload, break_glass, lecturer,
    combination, unit_offering, unit_proposal, registration_verification,
    election,
    community, group_transfer, cascade,
    solo_learner,
    impeachment,
    activity_club,
    financial,
    webhooks,
    unit_representation,
    assessment,
    # Communication module
    messages,
    announcements,
    notifications,
    files,
    forums,
    # Events module
    event,
    event_class,
    event_governance,
    # Module 006 — Projects & Innovation
    project,
    # Module 008 — Mentorship
    mentorship,
    # Module 010 — Student Productivity
    productivity,
    # Module 013 — PWA & External Engagement
    pwa_external,
    # Module 014 — System Administration extensions
    admin_platform,
)
from app.api.deps import require_module_active
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    version="0.1.0",
)

# The admin and external PWAs are deployed on their own subdomains, so every
# API call from them is cross-origin. Origins are configured (comma-separated)
# via CORS_ORIGINS.
from fastapi.middleware.cors import CORSMiddleware

_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Module 001
app.include_router(auth.router)
app.include_router(admin_roles.router)
app.include_router(admin.router)
app.include_router(break_glass.router)
app.include_router(lecturer.router)

# Module 002
app.include_router(academic.router)
app.include_router(combination.router)
app.include_router(unit_offering.router)
app.include_router(unit_proposal.router)
app.include_router(registration_verification.router)
app.include_router(upload.router)

# Module 003
app.include_router(group.router)
app.include_router(election.router)
app.include_router(community.router)
app.include_router(group_transfer.router)
app.include_router(cascade.router)
app.include_router(solo_learner.router)
app.include_router(impeachment.router)
app.include_router(activity_club.router)

# Module 004
app.include_router(unit_representation.router)

# Module 005
app.include_router(assessment.router)

# Module 012
app.include_router(financial.router)
app.include_router(webhooks.router)

# Communication module
app.include_router(messages.router)
app.include_router(announcements.router)
app.include_router(notifications.router)
app.include_router(files.router)
app.include_router(forums.router)

# Events module
app.include_router(event.router)
app.include_router(event_class.router)
app.include_router(event_governance.router)

# Module 006 — Projects & Innovation
app.include_router(
    project.router, dependencies=[Depends(require_module_active("projects"))])

# Module 008 — Mentorship
app.include_router(
    mentorship.router, dependencies=[Depends(require_module_active("mentorship"))])

# Module 010 — Student Productivity
app.include_router(
    productivity.router, dependencies=[Depends(require_module_active("productivity"))])

# Module 013 — PWA & External Engagement
app.include_router(
    pwa_external.router, dependencies=[Depends(require_module_active("external"))])

# Module 014 — System Administration extensions. Deliberately NOT gated by a
# kill switch: the Super Administrator must always be able to reach the switch
# to release it.
app.include_router(admin_platform.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
    }