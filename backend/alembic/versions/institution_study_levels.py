"""Store the study levels offered by an institution."""
from alembic import op
import sqlalchemy as sa


revision = "institution_study_levels"
down_revision = "modules006_014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "institutions",
        sa.Column(
            "study_levels", sa.JSON(), nullable=False,
            server_default=sa.text("'[]'"),
        ),
    )


def downgrade() -> None:
    op.drop_column("institutions", "study_levels")
