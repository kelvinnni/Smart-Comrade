"""Create an idempotent active student for security probes and CI.

    backend/venv/Scripts/python.exe scripts/seed_student_fixture.py

Password defaults to FixturePass123! and can be overridden with
FIXTURE_STUDENT_PASSWORD. The account is development/CI-only.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.academic import County, Institution, Region
from app.models.role import Permission, Role, RolePermission, UserRole
from app.models.user import User
from app.scripts.seed import role_permissions_map

EMAIL = "student.fixture@smartcomrade.app"


def _ensure_student_role(db, user_id: str) -> None:
    """Give the fixture the ordinary-student role, like a verified registration."""
    role = db.query(Role).filter(Role.code == "student").first()
    if not role:
        print("Warning: student role missing; run app/scripts/seed.py.", file=sys.stderr)
        return
    # Keep the role's read permissions in sync even on an older database that
    # was seeded before students could read the academic catalogue.
    for code in role_permissions_map().get("student", []):
        permission = db.query(Permission).filter(Permission.code == code).first()
        if not permission:
            continue
        exists = (
            db.query(RolePermission)
            .filter(
                RolePermission.role_id == role.id,
                RolePermission.permission_id == permission.id,
            )
            .first()
        )
        if not exists:
            db.add(RolePermission(role_id=role.id, permission_id=permission.id))
    link = (
        db.query(UserRole)
        .filter(UserRole.user_id == user_id, UserRole.role_id == role.id)
        .first()
    )
    if link:
        link.status = "active"
        link.start_date = link.start_date or datetime.now(timezone.utc)
        return
    db.add(
        UserRole(
            user_id=user_id,
            role_id=role.id,
            jurisdiction_type="self",
            jurisdiction_id=None,
            status="active",
            start_date=datetime.now(timezone.utc),
            notes="Student fixture role",
        )
    )


def main() -> int:
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == EMAIL).first()
        if existing:
            existing.account_status = "active"
            existing.email_verified = True
            existing.user_type = "student"
            _ensure_student_role(db, existing.id)
            db.commit()
            print(f"Student fixture already exists: {existing.id}")
            return 0

        institution = (
            db.query(Institution)
            .filter(Institution.status == "active")
            .first()
        ) or db.query(Institution).first()
        if not institution:
            region = db.query(Region).first()
            if not region:
                region = Region(code="CI-REG", name="CI Region")
                db.add(region)
                db.flush()
            county = db.query(County).filter(County.region_id == region.id).first()
            if not county:
                county = County(region_id=region.id, code="CI-COUNTY", name="CI County")
                db.add(county)
                db.flush()
            institution = Institution(
                name="Smart Comrade Test Institute",
                short_name="SCTI",
                code="SCTI",
                type="UNIVERSITY",
                study_levels=["undergraduate"],
                county_id=county.id,
                status="active",
            )
            db.add(institution)
            db.flush()

        password = os.environ.get("FIXTURE_STUDENT_PASSWORD", "FixturePass123!")
        user = User(
            first_name="Fixture",
            last_name="Student",
            email=EMAIL,
            username="fixture_student",
            password_hash=hash_password(password),
            user_type="student",
            account_status="active",
            email_verified=True,
            phone_verified=False,
            profile_visibility="private",
            institution_id=institution.id,
            registration_number="FIX/001/2026",
            registration_number_verified=True,
        )
        db.add(user)
        db.flush()
        _ensure_student_role(db, user.id)
        db.commit()
        db.refresh(user)
        print(f"Created student fixture {user.id} at {institution.name}.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
