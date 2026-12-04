"""finance module routers."""
from app.api.v1.finance import financial
from app.api.v1.finance import webhooks

ROUTERS = [
    financial.router,
    webhooks.router,
]

__all__ = ["ROUTERS"] + ['financial', 'webhooks']
