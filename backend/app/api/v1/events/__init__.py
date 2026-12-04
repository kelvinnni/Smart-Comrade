"""events module routers."""
from app.api.v1.events import event
from app.api.v1.events import event_class
from app.api.v1.events import event_governance

ROUTERS = [
    event.router,
    event_class.router,
    event_governance.router,
]

__all__ = ["ROUTERS"] + ['event', 'event_class', 'event_governance']
