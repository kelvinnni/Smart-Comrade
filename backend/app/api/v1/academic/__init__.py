"""academic module routers."""
from app.api.v1.academic import academic
from app.api.v1.academic import registration_catalog
from app.api.v1.academic import combination
from app.api.v1.academic import unit_offering
from app.api.v1.academic import unit_proposal
from app.api.v1.academic import registration_verification
from app.api.v1.academic import upload
from app.api.v1.academic import lecturer
from app.api.v1.academic import institution_subscription

ROUTERS = [
    registration_catalog.router,
    academic.router,
    combination.router,
    unit_offering.router,
    unit_proposal.router,
    registration_verification.router,
    upload.router,
    lecturer.router,
    institution_subscription.router,
]

__all__ = ["ROUTERS"] + ['academic', 'registration_catalog', 'combination', 'unit_offering', 'unit_proposal', 'registration_verification', 'upload', 'lecturer', 'institution_subscription']
