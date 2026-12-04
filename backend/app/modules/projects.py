"""Module facade: projects.

Canonical code lives in app.models / app.schemas / app.services.
This file only relates those layers for this module. It contains no
business logic, so it cannot drift from the implementations.
"""
# ruff: noqa: F401,F403

from app.models.project import *  # noqa: F401,F403
from app.models.project_innovation import *  # noqa: F401,F403
from app.schemas.project import *  # noqa: F401,F403
from app.services.project_service import *  # noqa: F401,F403
from app.services.project_team_service import *  # noqa: F401,F403
from app.services.project_workspace_service import *  # noqa: F401,F403
from app.services.project_submission_service import *  # noqa: F401,F403
from app.services.project_showcase_service import *  # noqa: F401,F403
from app.services.project_portfolio_service import *  # noqa: F401,F403
from app.services.project_notification_service import *  # noqa: F401,F403
from app.services.project_ai_service import *  # noqa: F401,F403
from app.services.project_innovation_service import *  # noqa: F401,F403
