"""Versioned API composition — Smart Comrade modules.

The platform is exposed as thirteen independent modules. Each module package
lives under ``app/api/v1/<module>/`` and exports its ``ROUTERS`` list. This file
only composes those lists; it contains no routing logic of its own.

Modules coordinate through the shared dependencies in ``app.api.deps`` and the
service layer — never by importing each other's routers.

The same composition is mounted twice in ``app.main``:

* ``/api/v1``  — the canonical versioned surface.
* ``/``        — deprecated aliases kept so existing PWA, native and
  integration clients continue to work unchanged.

Paths inside each router are preserved exactly; only the mount prefix differs.
"""
from fastapi import APIRouter, Depends

from app.api.deps import require_module_active
from app.api.v1 import (
    academic,
    assessment,
    communication,
    events,
    external,
    finance,
    groups,
    identity,
    mentorship,
    platform,
    productivity,
    projects,
    representation,
)


def _compose(name: str, routers: list, dependencies: list | None = None) -> APIRouter:
    """Compose a module package's routers into one mountable router.

    ``dependencies`` are applied to every route the module contributes, which
    is how a module-level kill switch covers the whole module.
    """
    inner = APIRouter(tags=[f"module:{name}"])
    for domain_router in routers:
        inner.include_router(domain_router)
    module = APIRouter()
    module.include_router(inner, dependencies=dependencies or [])
    return module


identity_module = _compose("identity", identity.ROUTERS)
academic_module = _compose("academic", academic.ROUTERS)
groups_module = _compose("groups", groups.ROUTERS)
representation_module = _compose("representation", representation.ROUTERS)
assessment_module = _compose("assessment", assessment.ROUTERS)
finance_module = _compose("finance", finance.ROUTERS)
communication_module = _compose("communication", communication.ROUTERS)
events_module = _compose("events", events.ROUTERS)

projects_module = _compose(
    "projects", projects.ROUTERS,
    dependencies=[Depends(require_module_active("projects"))],
)
mentorship_module = _compose(
    "mentorship", mentorship.ROUTERS,
    dependencies=[Depends(require_module_active("mentorship"))],
)
productivity_module = _compose(
    "productivity", productivity.ROUTERS,
    dependencies=[Depends(require_module_active("productivity"))],
)
external_module = _compose(
    "external", external.ROUTERS,
    dependencies=[Depends(require_module_active("external"))],
)

# Deliberately not gated: the Super Administrator must always be able to reach
# the kill switches in order to release them.
platform_module = _compose("platform", platform.ROUTERS)

MODULES = {
    "identity": identity_module,
    "academic": academic_module,
    "groups": groups_module,
    "representation": representation_module,
    "assessment": assessment_module,
    "finance": finance_module,
    "communication": communication_module,
    "events": events_module,
    "projects": projects_module,
    "mentorship": mentorship_module,
    "productivity": productivity_module,
    "external": external_module,
    "platform": platform_module,
}


def build_module_router() -> APIRouter:
    """Return one router containing every module, in a stable order."""
    api = APIRouter()
    for module in MODULES.values():
        api.include_router(module)
    return api
