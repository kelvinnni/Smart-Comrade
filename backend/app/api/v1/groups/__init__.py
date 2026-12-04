"""groups module routers."""
from app.api.v1.groups import group
from app.api.v1.groups import election
from app.api.v1.groups import community
from app.api.v1.groups import group_transfer
from app.api.v1.groups import cascade
from app.api.v1.groups import solo_learner
from app.api.v1.groups import impeachment
from app.api.v1.groups import activity_club

ROUTERS = [
    group.router,
    election.router,
    community.router,
    group_transfer.router,
    cascade.router,
    solo_learner.router,
    impeachment.router,
    activity_club.router,
]

__all__ = ["ROUTERS"] + ['group', 'election', 'community', 'group_transfer', 'cascade', 'solo_learner', 'impeachment', 'activity_club']
