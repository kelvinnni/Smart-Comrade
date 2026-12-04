"""Classify programmes by study level.

Registration now requires a study level and filters courses by it, so every
course needs a level. Existing rows are backfilled from their names; anything
that cannot be classified stays NULL and is not offered in the registration
catalog until an administrator sets a level.
"""
from alembic import op
import sqlalchemy as sa


revision = "course_study_level"
down_revision = "content_reports_001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "courses",
        sa.Column("study_level", sa.String(length=32), nullable=True),
    )
    op.create_index("ix_courses_study_level", "courses", ["study_level"])
    op.create_check_constraint(
        "ck_course_study_level",
        "courses",
        "study_level IS NULL OR study_level IN ("
        "'certificate','diploma','bachelors','postgraduate_certificate',"
        "'postgraduate_diploma','masters','doctoral')",
    )

    # Most specific names first: "Postgraduate Diploma" must not fall into
    # "diploma", and a Bachelor of Education must not fall into "certificate".
    op.execute(sa.text("""
        UPDATE courses
        SET study_level = CASE
            WHEN name ILIKE '%phd%' OR name ILIKE '%doctor%' THEN 'doctoral'
            WHEN name ILIKE '%master%' THEN 'masters'
            WHEN name ILIKE '%postgraduate diploma%' THEN 'postgraduate_diploma'
            WHEN name ILIKE '%postgraduate certificate%' THEN 'postgraduate_certificate'
            WHEN name ILIKE '%bachelor%' OR name ILIKE '%undergraduate%' THEN 'bachelors'
            WHEN name ILIKE '%diploma%' THEN 'diploma'
            WHEN name ILIKE '%certificate%' THEN 'certificate'
            ELSE NULL
        END
        WHERE study_level IS NULL
    """))


def downgrade() -> None:
    op.drop_constraint("ck_course_study_level", "courses", type_="check")
    op.drop_index("ix_courses_study_level", table_name="courses")
    op.drop_column("courses", "study_level")
