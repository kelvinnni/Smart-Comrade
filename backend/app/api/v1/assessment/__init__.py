"""assessment module routers."""
from app.api.v1.assessment import assessment

ROUTERS = [
    assessment.router,
]

__all__ = ["ROUTERS"] + ['assessment']
