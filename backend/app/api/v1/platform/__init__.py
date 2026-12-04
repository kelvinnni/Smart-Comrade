"""platform module routers."""
from app.api.v1.platform import admin_platform, discovery

ROUTERS = [
    admin_platform.router,
    discovery.router,
]

__all__ = ["ROUTERS"] + ['admin_platform', 'discovery']
