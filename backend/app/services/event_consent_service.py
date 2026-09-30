"""
Consent service — the class consent bridge + recording consent governance.

The consent bridge answers one question: should a lecturer see who
attended their own class?

  Unit Instructor Mode  the lecturer is the unit's verified instructor.
                        Attendance is visible in full, no opt-in, and the
                        student is informed at join time.
  Seminar Mode          the lecturer does not teach the unit. Attendance
                        defaults to count-only. A student may share
                        individual fields (name, email, registration
                        number) within a 72-hour window, per field, and
                        revoke while the window is open.

The rule underneath: a stranger with no verified relationship receives
nothing; a verified participant receives only what the relationship
justifies; the student decides otherwise.

Recording governance:
  Recording is opt-in and consent-gated. A grant is per event, per
  participant, and revocable while the retention window is open. The
  recording file lives on the provider; only metadata is stored.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.event_class import (
    ClassAttendance,
    ClassAttendanceConsent,
    EventClass,
    SEMINAR_CONSENT_WINDOW_HOURS,
)
from app.models.event_meeting import (
    RecordingConsentGrant,
)
from app.models.user import User


logger = logging.getLogger(__name__)


class EventConsentError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ============================================================================
# Class consent bridge
# ============================================================================

def ensure_class_consents(
    db: Session, *, event_class: EventClass,
) -> int:
    """
    Materialise a consent row for every attendee of the class.

    Unit Instructor Mode  status='shared', all fields shared.
    Seminar Mode          status='pending', nothing shared, window opens
                          at session end + 72h.
    """
    expires = _aware(event_class.ends_at) + timedelta(
        hours=SEMINAR_CONSENT_WINDOW_HOURS,
    )
    attendee_ids = [
        r[0] for r in (
            db.query(ClassAttendance.user_id)
            .filter(ClassAttendance.class_id == event_class.id)
            .distinct()
            .all()
        )
    ]
    created = 0
    for uid in attendee_ids:
        exists = (
            db.query(ClassAttendanceConsent)
            .filter(
                ClassAttendanceConsent.class_id == event_class.id,
                ClassAttendanceConsent.student_id == uid,
            )
            .first()
        )
        if exists:
            continue
        unit_mode = event_class.consent_mode == "unit_instructor"
        db.add(ClassAttendanceConsent(
            class_id=event_class.id,
            student_id=uid,
            lecturer_id=event_class.lecturer_id,
            status="shared" if unit_mode else "pending",
            share_name=unit_mode,
            share_email=unit_mode,
            share_registration_number=unit_mode,
            consent_window_expires_at=expires,
            shared_at=_now() if unit_mode else None,
        ))
        created += 1
    if created:
        db.commit()
    return created


def list_my_consents(
    db: Session, *, student_id: str, limit: int = 200,
) -> list[ClassAttendanceConsent]:
    return (
        db.query(ClassAttendanceConsent)
        .filter(ClassAttendanceConsent.student_id == student_id)
        .order_by(ClassAttendanceConsent.created_at.desc())
        .limit(limit)
        .all()
    )


def share_consent(
    db: Session, *,
    class_id: str,
    student_id: str,
    share_name: bool = True,
    share_email: bool = False,
    share_registration_number: bool = False,
    institutional_reason: str | None = None,
) -> ClassAttendanceConsent:
    """
    A seminar-mode student opts in, per field. Sharing the registration
    number requires a declared institutional reason.
    """
    consent = (
        db.query(ClassAttendanceConsent)
        .filter(
            ClassAttendanceConsent.class_id == class_id,
            ClassAttendanceConsent.student_id == student_id,
        )
        .first()
    )
    if not consent:
        raise EventConsentError("Consent record not found.", 404)
    if consent.status == "expired" or _now() > _aware(
        consent.consent_window_expires_at,
    ):
        raise EventConsentError(
            "The 72-hour consent window for this class has closed.", 409,
        )
    if share_registration_number and not (
        institutional_reason and institutional_reason.strip()
    ):
        raise EventConsentError(
            "Sharing your registration number requires the lecturer's "
            "institutional reason.",
            400,
        )

    consent.share_name = share_name
    consent.share_email = share_email
    consent.share_registration_number = share_registration_number
    consent.institutional_reason = institutional_reason
    consent.status = "shared"
    consent.shared_at = _now()
    consent.withdrawn_at = None
    db.commit()
    db.refresh(consent)
    return consent


def revoke_consent(
    db: Session, *, class_id: str, student_id: str,
) -> ClassAttendanceConsent:
    consent = (
        db.query(ClassAttendanceConsent)
        .filter(
            ClassAttendanceConsent.class_id == class_id,
            ClassAttendanceConsent.student_id == student_id,
        )
        .first()
    )
    if not consent:
        raise EventConsentError("Consent record not found.", 404)
    if _now() > _aware(consent.consent_window_expires_at):
        raise EventConsentError(
            "The consent window has closed; consent can no longer be "
            "revoked.",
            409,
        )
    consent.status = "withdrawn"
    consent.share_name = False
    consent.share_email = False
    consent.share_registration_number = False
    consent.withdrawn_at = _now()
    db.commit()
    db.refresh(consent)
    return consent


def lecturer_attendance_view(
    db: Session, *, class_id: str, lecturer_id: str,
) -> dict:
    """
    The consent bridge in action.

    Unit Instructor Mode  full attendance, names included.
    Seminar Mode          count-only plus the rows for students who opted
                          in, carrying only the fields they shared.
    """
    event_class = (
        db.query(EventClass).filter(EventClass.id == class_id).first()
    )
    if not event_class:
        raise EventConsentError("Class not found.", 404)
    if event_class.lecturer_id != lecturer_id:
        raise EventConsentError(
            "Only the class lecturer may view attendance.", 403,
        )

    rows = (
        db.query(ClassAttendance)
        .filter(ClassAttendance.class_id == class_id)
        .order_by(ClassAttendance.total_duration_seconds.desc())
        .all()
    )
    total = len(rows)
    counts: dict[str, int] = {}
    for r in rows:
        counts[r.classification] = counts.get(r.classification, 0) + 1

    if event_class.consent_mode == "unit_instructor":
        out = []
        for r in rows:
            user = db.query(User).filter(User.id == r.user_id).first()
            out.append({
                "user_id": r.user_id,
                "name": (
                    f"{user.first_name} {user.last_name}" if user else None
                ),
                "total_duration_seconds": r.total_duration_seconds,
                "classification": r.classification,
                "first_joined_at": r.first_joined_at,
                "last_left_at": r.last_left_at,
            })
        return {
            "mode": "unit_instructor",
            "count_only": False,
            "total": total,
            "classification_counts": counts,
            "participants": out,
        }

    # Seminar mode — counts plus opted-in identities, field by field.
    consents = (
        db.query(ClassAttendanceConsent)
        .filter(ClassAttendanceConsent.class_id == class_id)
        .all()
    )
    shared_by_user = {
        c.student_id: c for c in consents if c.status == "shared"
    }
    identified = []
    for r in rows:
        c = shared_by_user.get(r.user_id)
        if not c:
            continue
        user = db.query(User).filter(User.id == r.user_id).first()
        entry = {
            "user_id": r.user_id,
            "total_duration_seconds": r.total_duration_seconds,
            "classification": r.classification,
        }
        if c.share_name and user:
            entry["name"] = f"{user.first_name} {user.last_name}"
        if c.share_email and user:
            entry["email"] = user.email
        if c.share_registration_number and user:
            entry["registration_number"] = user.registration_number
            entry["institutional_reason"] = c.institutional_reason
        identified.append(entry)

    return {
        "mode": "seminar",
        "count_only": True,
        "total": total,
        "classification_counts": counts,
        "participants": identified,
        "identities_shared": len(identified),
    }


def expire_stale_consents(db: Session) -> int:
    """Mark consents whose 72-hour window has closed as expired."""
    now = _now()
    stale = (
        db.query(ClassAttendanceConsent)
        .filter(
            ClassAttendanceConsent.consent_window_expires_at <= now,
            ClassAttendanceConsent.status.in_(("pending", "shared")),
        )
        .all()
    )
    for c in stale:
        # A shared consent outlives the window as a record but can no
        # longer be revoked; pending consent simply expires.
        if c.status == "pending":
            c.status = "expired"
    if stale:
        db.commit()
    return sum(1 for c in stale if c.status == "expired")


# ============================================================================
# Recording consent governance
# ============================================================================

def grant_recording_consent(
    db: Session, *,
    event_id: str,
    user_id: str,
    retention_days: int = 90,
) -> RecordingConsentGrant:
    grant = (
        db.query(RecordingConsentGrant)
        .filter(
            RecordingConsentGrant.event_id == event_id,
            RecordingConsentGrant.user_id == user_id,
        )
        .first()
    )
    now = _now()
    if not grant:
        grant = RecordingConsentGrant(event_id=event_id, user_id=user_id)
        db.add(grant)
        db.flush()
    grant.status = "granted"
    grant.granted_at = now
    grant.revoked_at = None
    grant.retention_expires_at = now + timedelta(days=retention_days)
    db.commit()
    db.refresh(grant)
    return grant


def revoke_recording_consent(
    db: Session, *, event_id: str, user_id: str,
) -> RecordingConsentGrant:
    grant = (
        db.query(RecordingConsentGrant)
        .filter(
            RecordingConsentGrant.event_id == event_id,
            RecordingConsentGrant.user_id == user_id,
        )
        .first()
    )
    if not grant:
        raise EventConsentError("No recording consent on record.", 404)
    if (
        grant.retention_expires_at
        and _now() > _aware(grant.retention_expires_at)
    ):
        raise EventConsentError(
            "The recording has been removed from the provider; consent "
            "can no longer be revoked.",
            409,
        )
    grant.status = "revoked"
    grant.revoked_at = _now()
    db.commit()
    db.refresh(grant)
    return grant


def list_recording_consents(
    db: Session, *, event_id: str,
) -> list[RecordingConsentGrant]:
    return (
        db.query(RecordingConsentGrant)
        .filter(RecordingConsentGrant.event_id == event_id)
        .all()
    )


def recording_governance(db: Session, *, event_id: str) -> dict:
    """
    The governance summary an organiser sees before publishing a
    recording: how many attendees granted consent, how many declined,
    and whether publication is permitted.
    """
    from app.services.event_notification_service import (
        publisher_and_attendee_ids,
    )
    from app.models.event import Event

    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventConsentError("Event not found.", 404)

    attendee_ids = set(publisher_and_attendee_ids(db, event))
    attendee_ids.discard(event.publisher_id)  # the organiser is not a subject

    grants = {
        g.user_id: g for g in list_recording_consents(db, event_id=event_id)
    }
    granted = [u for u in attendee_ids
               if grants.get(u) and grants[u].status == "granted"]
    declined = [u for u in attendee_ids
                if grants.get(u) and grants[u].status == "declined"]
    unknown = [u for u in attendee_ids
               if u not in grants or grants[u].status in ("revoked", "expired")]

    return {
        "event_id": event_id,
        "attendee_count": len(attendee_ids),
        "granted": len(granted),
        "declined": len(declined),
        "undetermined": len(unknown),
        # A recording may be published only when every attendee has a
        # live grant. Anyone who declined or is undetermined must be
        # excluded from publication (provider-side editing). With no
        # attendees there is no one to protect, so publication is
        # permitted.
        "publication_permitted": not declined and not unknown,
        "non_consenting_user_ids": declined + unknown,
    }
