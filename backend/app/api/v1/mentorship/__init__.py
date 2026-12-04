"""mentorship module routers."""
from app.api.v1.mentorship import mentorship

ROUTERS = [
    mentorship.router,
]

__all__ = ["ROUTERS"] + ['mentorship']
