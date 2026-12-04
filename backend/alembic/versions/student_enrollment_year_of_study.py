"""Record the year of study on each enrollment.

Registration now captures the student's year (1 = first year) and offers only
that year's units, so the enrollment keeps the year it belongs to. Existing
enrollments stay NULL until an administrator corrects them.
"""
from alembic import op
import sqlalchemy as sa


revision = "student_enrollment_year_of_study"
down_revision = "course_study_level"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "student_enrollments",
        sa.Column("year_of_study", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "ck_enrollment_year_of_study",
        "student_enrollments",
        "year_of_study IS NULL OR (year_of_study BETWEEN 1 AND 10)",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_enrollment_year_of_study", "student_enrollments", type_="check",
    )
    op.drop_column("student_enrollments", "year_of_study")
