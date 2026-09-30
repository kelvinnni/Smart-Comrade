"""
Recording service — receives provider callbacks and stores metadata.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import Event, EventRecording
from app.services.event_service import EventError


logger = logging.getLogger(__name__)

VALID_TYPES = ("video", "audio", "transcript")
VALID_PUBLICATION = ("private", "participants", "public")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def register_recording(
    db: Session, *, event_id: str,
    url: str, recording_type: str = "video",
    provider_recording_id: str | None = None,
    duration_seconds: int | None = None,
    file_size_bytes: int | None = None,
) -> EventRecording:
    if recording_type not in VALID_TYPES:
        raise EventError(f"Invalid recording_type '{recording_type}'.", 400)
    if not url:
        raise EventError("Recording URL is required.", 400)

    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise EventError("Event not found.", 404)

    recording = EventRecording(
        event_id=event_id,
        url=url,
        recording_type=recording_type,
        provider_recording_id=provider_recording_id,
        duration_seconds=duration_seconds,
        file_size_bytes=file_size_bytes,
        publication="private",
    )
    db.add(recording)
    db.commit()
    db.refresh(recording)

    try:
        from app.services import event_notification_service as notif_svc
        notif_svc.notify_recording_available(
            db, event=event, recording_id=recording.id, url=url,
        )
    except Exception:
        logger.exception(
            "[event.recording] availability notification failed for %s",
            recording.id,
        )
    return recording


def list_recordings(
    db: Session, *, event_id: str,
) -> list[EventRecording]:
    return (
        db.query(EventRecording)
        .filter(EventRecording.event_id == event_id)
        .order_by(EventRecording.created_at.desc())
        .all()
    )


def set_publication(
    db: Session, *, recording_id: str, publication: str,
) -> EventRecording:
    if publication not in VALID_PUBLICATION:
        raise EventError(f"Invalid publication '{publication}'.", 400)
    rec = db.query(EventRecording).filter(
        EventRecording.id == recording_id,
    ).first()
    if not rec:
        raise EventError("Recording not found.", 404)

    # Recording consent governance. Publishing to participants or the
    # public requires every attendee to hold a live consent grant.
    if publication != "private":
        from app.services import event_consent_service as consent_svc
        gov = consent_svc.recording_governance(db, event_id=rec.event_id)
        if not gov["publication_permitted"]:
            raise EventError(
                "Recording cannot be published while attendees have not "
                "granted consent "
                f"({gov['declined']} declined, {gov['undetermined']} "
                "undetermined). Exclude non-consenting participants "
                "before publishing.",
                409,
            )

    rec.publication = publication
    rec.published_at = _now() if publication != "private" else None
    db.commit()
    db.refresh(rec)
    return rec


def expire_due_recordings(db: Session, *, batch_size: int = 200) -> int:
    """
    Recording files live on the provider. When a recording's expiry has
    passed the metadata is retained but the publication is reduced to
    private and participants are told the recording was removed.
    """
    now = _now()
    rows = (
        db.query(EventRecording)
        .filter(
            EventRecording.expires_at.isnot(None),
            EventRecording.expires_at <= now,
            EventRecording.publication != "private",
        )
        .limit(batch_size)
        .all()
    )
    for rec in rows:
        rec.publication = "private"
        rec.published_at = None
        try:
            from app.services import event_notification_service as notif_svc
            event = db.query(Event).filter(Event.id == rec.event_id).first()
            if event:
                notif_svc.notify_recording_removed(
                    db, event=event, recording_id=rec.id,
                )
        except Exception:
            logger.exception(
                "[event.recording] removal notification failed for %s", rec.id,
            )
    if rows:
        db.commit()
    return len(rows)