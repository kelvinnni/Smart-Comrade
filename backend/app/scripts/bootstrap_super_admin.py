"""
Bootstrap a single, ready-to-use Super Administrator account.

Unlike `app.scripts.seed --super-admin` this script does more than upsert the
user row: it makes the account loginable and complete.

  1. Seeds roles + permissions (idempotent, reuses app.scripts.seed).
  2. Creates or repairs the user row (active, email verified).
  3. Grants the `super_admin` role on the platform jurisdiction.
  4. Turns on email-based 2FA so the login flow is
         password -> OTP emailed -> verify OTP -> admin session
     instead of the TOTP setup detour an admin without 2FA would hit.
  5. Clears any lockout left behind by earlier failed attempts.

Usage (from the `backend` directory):

    python -m app.scripts.bootstrap_super_admin ^
        --email boss@example.com --password "SomePassword123!"

Idempotent: running it twice leaves exactly one active super_admin role.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.role import Role, UserRole
from app.models.user import User
from app.scripts.seed import create_super_admin, seed_roles_and_permissions

SUPER_ADMIN_ROLE_CODE = "super_admin"
TWO_FACTOR_METHOD_EMAIL = "email"


def ensure_user(db, email: str, password: str) -> User:
    """Create the super admin user, or repair an existing row."""
    normalized = email.lower().strip()
    user = db.query(User).filter(User.email == normalized).first()

    if user is None:
        user = User(
            first_name="Super",
            last_name="Admin",
            email=normalized,
            phone=None,
            password_hash=hash_password(password),
            user_type="admin",
            account_status="active",
            email_verified=True,
            is_bootstrap_admin=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"+ created user {normalized}")
        return user

    user.password_hash = hash_password(password)
    user.account_status = "active"
    user.email_verified = True
    user.is_bootstrap_admin = True
    if not user.user_type:
        user.user_type = "admin"
    db.commit()
    db.refresh(user)
    print(f"= refreshed password/status for existing user {normalized}")
    return user


def grant_super_admin_role(db, user: User) -> None:
    role = db.query(Role).filter(Role.code == SUPER_ADMIN_ROLE_CODE).first()
    if role is None:
        raise RuntimeError(
            "super_admin role is missing - permission seeding did not run."
        )

    active = (
        db.query(UserRole)
        .filter(
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
            UserRole.status == "active",
        )
        .first()
    )
    if active:
        print("= super_admin role already active")
        return

    db.add(
        UserRole(
            user_id=user.id,
            role_id=role.id,
            jurisdiction_type="platform",
            jurisdiction_id=None,
            status="active",
            start_date=datetime.now(timezone.utc),
            granted_at=datetime.now(timezone.utc),
            notes="Bootstrap super admin (app.scripts.bootstrap_super_admin)",
        )
    )
    db.commit()
    print("+ granted super_admin role (platform jurisdiction)")


def enable_email_two_factor(db, user: User) -> None:
    """Email 2FA is what produces the OTP the login screen asks for."""
    user.two_factor_enabled = True
    user.two_factor_method = TWO_FACTOR_METHOD_EMAIL
    user.two_factor_secret = None
    db.commit()
    print("+ email 2FA enabled (login issues a 6-digit OTP)")


def clear_lockout(db, user: User) -> None:
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()


def bootstrap(db, email: str, password: str) -> None:
    seed_roles_and_permissions(db)

    # The stock helper is reused for its row/role creation, but it refuses
    # passwords shorter than 12 characters, so it is best-effort only.
    try:
        create_super_admin(db, email, password)
    except ValueError as exc:
        print(f"! stock seeder skipped: {exc}")

    user = ensure_user(db, email, password)
    grant_super_admin_role(db, user)
    enable_email_two_factor(db, user)
    clear_lockout(db, user)

    print("")
    print("Super admin ready:")
    print(f"  id     : {user.id}")
    print(f"  email  : {user.email}")
    print(f"  status : {user.account_status}")
    print(f"  2FA    : {user.two_factor_method}")
    print("  login  : password -> OTP by email -> /hub/super-admin")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create/repair a Super Administrator login.",
    )
    parser.add_argument("--email", required=True, help="Super admin email.")
    parser.add_argument("--password", required=True, help="Super admin password.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        bootstrap(db, args.email, args.password)
    except Exception as exc:  # noqa: BLE001 - CLI surface
        db.rollback()
        print(f"ERROR: {exc}")
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
