"""communication module routers."""
from app.api.v1.communication import messages
from app.api.v1.communication import announcements
from app.api.v1.communication import notifications
from app.api.v1.communication import files
from app.api.v1.communication import forums

ROUTERS = [
    messages.router,
    announcements.router,
    notifications.router,
    files.router,
    forums.router,
]

__all__ = ["ROUTERS"] + ['messages', 'announcements', 'notifications', 'files', 'forums']
