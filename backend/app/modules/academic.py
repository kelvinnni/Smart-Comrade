"""Module facade: academic.

Canonical code lives in app.models / app.schemas / app.services.
This file only relates those layers for this module. It contains no
business logic, so it cannot drift from the implementations.
"""
# ruff: noqa: F401,F403

from app.models.academic import *  # noqa: F401,F403
from app.models.combination import *  # noqa: F401,F403
from app.models.unit_offering import *  # noqa: F401,F403
from app.models.unit_proposal import *  # noqa: F401,F403
from app.models.registration_verification import *  # noqa: F401,F403
from app.models.upload import *  # noqa: F401,F403
from app.models.lecturer_affiliation import *  # noqa: F401,F403
from app.models.institution_subscription import *  # noqa: F401,F403
from app.schemas.academic import *  # noqa: F401,F403
from app.schemas.combination import *  # noqa: F401,F403
from app.schemas.unit_offering import *  # noqa: F401,F403
from app.schemas.unit_proposal import *  # noqa: F401,F403
from app.schemas.registration_verification import *  # noqa: F401,F403
from app.schemas.upload import *  # noqa: F401,F403
from app.schemas.lecturer import *  # noqa: F401,F403
from app.schemas.institution_subscription import *  # noqa: F401,F403
from app.services.academic_service import *  # noqa: F401,F403
from app.services.combination_service import *  # noqa: F401,F403
from app.services.unit_offering_service import *  # noqa: F401,F403
from app.services.unit_proposal_service import *  # noqa: F401,F403
from app.services.registration_verification_service import *  # noqa: F401,F403
from app.services.upload_service import *  # noqa: F401,F403
from app.services.ocr_service import *  # noqa: F401,F403
from app.services.lecturer_service import *  # noqa: F401,F403
from app.services.institution_subscription_service import *  # noqa: F401,F403
