"""external module routers."""
from app.api.v1.external import pwa_external

ROUTERS = [
    pwa_external.router,
]

__all__ = ["ROUTERS"] + ['pwa_external']
