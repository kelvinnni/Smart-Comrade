"""productivity module routers."""
from app.api.v1.productivity import productivity

ROUTERS = [
    productivity.router,
]

__all__ = ["ROUTERS"] + ['productivity']
