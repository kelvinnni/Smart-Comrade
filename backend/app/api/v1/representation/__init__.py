"""representation module routers."""
from app.api.v1.representation import unit_representation

ROUTERS = [
    unit_representation.router,
]

__all__ = ["ROUTERS"] + ['unit_representation']
