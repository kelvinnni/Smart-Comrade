"""identity module routers."""
from app.api.v1.identity import auth
from app.api.v1.identity import admin_roles
from app.api.v1.identity import admin
from app.api.v1.identity import break_glass

ROUTERS = [
    auth.router,
    admin_roles.router,
    admin.router,
    break_glass.router,
]

__all__ = ["ROUTERS"] + ['auth', 'admin_roles', 'admin', 'break_glass']
