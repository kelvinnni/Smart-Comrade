"""Public academic catalog for student registration.

Registration happens before a student has an account, so it cannot call the
authenticated academic-structure endpoints. This router exposes only the
approved, active structure a student must choose from — and nothing about an
institution beyond what the choice itself needs (id, code, name, type).

Every list is filtered to active records. Pending, suspended, deactivated and
rejected institutions are never offered, so a student cannot bind an account to
an institution that is not approved.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.academic import (
    AcademicYear,
    County,
    Course,
    Institution,
    Region,
    School,
    Semester,
    Unit,
)

from app.schemas.academic import STUDY_LEVEL_LABELS, StudyLevel

router = APIRouter(prefix="/registration", tags=["Registration Catalog"])

_OPEN_PERIOD_STATUSES = ("active", "upcoming")

_INSTITUTION_TYPES: list[dict[str, str]] = [
    {"code": "UNIVERSITY", "label": "University"},
    {"code": "UNIVERSITY_COLLEGE", "label": "University College"},
    {"code": "COLLEGE", "label": "College"},
    {"code": "POLYTECHNIC", "label": "Polytechnic"},
    {"code": "TVET", "label": "TVET Institution"},
    {"code": "TECHNICAL_INSTITUTE", "label": "Technical Institute"},
    {"code": "KMTC", "label": "KMTC"},
    {"code": "TTC", "label": "Teacher Training College"},
    {"code": "OTHER", "label": "Other"},
]


def _region(row: Region) -> dict:
    return {"id": row.id, "code": row.code, "name": row.name}


def _county(row: County) -> dict:
    return {
        "id": row.id,
        "region_id": row.region_id,
        "code": row.code,
        "name": row.name,
    }


def _institution(row: Institution) -> dict:
    return {
        "id": row.id,
        "code": row.code,
        "name": row.name,
        "short_name": row.short_name,
        "type": row.type,
        "county_id": row.county_id,
        "study_levels": list(row.study_levels or []),
        # Public branding only; no other institution data is exposed here.
        "logo_url": row.logo_url,
    }


def _school(row: School) -> dict:
    return {
        "id": row.id,
        "institution_id": row.institution_id,
        "code": row.code,
        "name": row.name,
    }


def _course(row: Course) -> dict:
    return {
        "id": row.id,
        "school_id": row.school_id,
        "code": row.code,
        "name": row.name,
        "study_level": row.study_level,
        "duration_years": row.duration_years,
    }


def _unit(row: Unit) -> dict:
    return {
        "id": row.id,
        "course_id": row.course_id,
        "code": row.code,
        "name": row.name,
        "year_level": row.year_level,
        "semester_number": row.semester_number,
    }


def _academic_year(row: AcademicYear) -> dict:
    return {
        "id": row.id,
        "institution_id": row.institution_id,
        "name": row.name,
        "start_date": row.start_date,
        "end_date": row.end_date,
        "status": row.status,
    }


def _semester(row: Semester) -> dict:
    return {
        "id": row.id,
        "academic_year_id": row.academic_year_id,
        "number": row.number,
        "name": row.name,
        "start_date": row.start_date,
        "end_date": row.end_date,
        "status": row.status,
    }


@router.get("/options")
def registration_options(db: Session = Depends(get_db)):
    """Bootstrap payload: regions, institution types, study and year levels."""
    regions = db.query(Region).order_by(Region.name).all()
    return {
        "regions": [_region(row) for row in regions],
        "institution_types": _INSTITUTION_TYPES,
        "study_levels": [
            {"code": code, "label": label}
            for code, label in STUDY_LEVEL_LABELS.items()
        ],
        "campus_roles": ["main", "branch"],
        "year_levels": [1, 2, 3, 4, 5],
    }


@router.get("/regions")
def registration_regions(db: Session = Depends(get_db)):
    return [_region(row) for row in db.query(Region).order_by(Region.name).all()]


@router.get("/counties")
def registration_counties(
    region_id: str | None = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(County)
    if region_id:
        query = query.filter(County.region_id == region_id)
    return [_county(row) for row in query.order_by(County.name).all()]


@router.get("/institutions")
def registration_institutions(
    county_id: str | None = Query(None),
    region_id: str | None = Query(None),
    type: str | None = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Institution).filter(Institution.status == "active")
    if county_id:
        query = query.filter(Institution.county_id == county_id)
    if region_id:
        query = query.join(County, County.id == Institution.county_id).filter(
            County.region_id == region_id
        )
    if type:
        query = query.filter(Institution.type == type)
    return [_institution(row) for row in query.order_by(Institution.name).all()]


@router.get("/schools")
def registration_schools(
    institution_id: str = Query(...),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(School)
        .filter(
            School.institution_id == institution_id,
            School.status == "active",
        )
        .order_by(School.name)
        .all()
    )
    return [_school(row) for row in rows]


@router.get("/courses")
def registration_courses(
    school_id: str = Query(...),
    study_level: StudyLevel | None = Query(
        None,
        description="Offer only programmes that lead to this qualification level.",
    ),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Course)
        .filter(
            Course.school_id == school_id,
            Course.status == "active",
            *([Course.study_level == study_level] if study_level else []),
        )
        .order_by(Course.name)
        .all()
    )
    return [_course(row) for row in rows]


@router.get("/academic-years")
def registration_academic_years(
    institution_id: str = Query(...),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AcademicYear)
        .filter(
            AcademicYear.institution_id == institution_id,
            AcademicYear.status.in_(_OPEN_PERIOD_STATUSES),
        )
        .order_by(AcademicYear.start_date)
        .all()
    )
    return [_academic_year(row) for row in rows]


@router.get("/semesters")
def registration_semesters(
    academic_year_id: str = Query(...),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Semester)
        .filter(
            Semester.academic_year_id == academic_year_id,
            Semester.status.in_(_OPEN_PERIOD_STATUSES),
        )
        .order_by(Semester.number)
        .all()
    )
    return [_semester(row) for row in rows]


@router.get("/units")
def registration_units(
    course_id: str = Query(...),
    semester_id: str | None = Query(None),
    year_level: int | None = Query(None),
    study_level: StudyLevel | None = Query(
        None,
        description="Reject a course that does not belong to this level.",
    ),
    db: Session = Depends(get_db),
):
    """Active units for a course, narrowed by semester or year when given."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")

    # Units follow their programme's level, so a mismatched level must not
    # silently return units the student is not eligible to take.
    if study_level and course.study_level and course.study_level != study_level:
        raise HTTPException(
            status_code=400,
            detail="This course is not offered at the selected study level.",
        )

    if (
        year_level is not None
        and course.duration_years
        and year_level > course.duration_years
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                f"This programme runs for {course.duration_years} "
                f"year{'s' if course.duration_years != 1 else ''}."
            ),
        )

    query = db.query(Unit).filter(Unit.course_id == course_id, Unit.status == "active")

    if semester_id:
        semester = db.query(Semester).filter(Semester.id == semester_id).first()
        if not semester:
            raise HTTPException(status_code=404, detail="Semester not found.")
        query = query.filter(Unit.semester_number == semester.number)

    if year_level is not None:
        query = query.filter(Unit.year_level == year_level)

    rows = query.order_by(Unit.year_level, Unit.semester_number, Unit.code).all()
    return [_unit(row) for row in rows]
