"""projects module routers."""
from app.api.v1.projects import project

ROUTERS = [
    project.router,
]

__all__ = ["ROUTERS"] + ['project']
