"""
Meeting provider webhook dispatcher.

Normalises incoming payloads from Zoom, Google Meet, and Jitsi into a
common shape, then routes to the attendance and recording services.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.event_class import EventClass
from app.services import event_attendance_service as att_svc
from app.services import event_class_service as class_svc
from app.services import event_consent_service as consent_svc
from app.services import event_recording_service as rec_svc


logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_ts(raw) -> datetime | None:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw
    try:
        if isinstance(raw, (int, float)):
            return datetime.fromtimestamp(raw, tz=timezone.utc)
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except Exception:
        return None


def _find_event_by_meeting(
    db: Session, *, provider: str, meeting_id: str,
) -> Event | None:
    return (
        db.query(Event)
        .filter(
            Event.meeting_provider == provider,
            Event.meeting_id == meeting_id,
        )
        .first()
    )


def _find_class_by_meeting(
    db: Session, *, provider: str, meeting_id: str,
) -> EventClass | None:
    return (
        db.query(EventClass)
        .filter(
            EventClass.meeting_provider == provider,
            EventClass.meeting_id == meeting_id,
        )
        .first()
    )


def handle_zoom_event(db: Session, payload: dict) -> dict:
    return _handle(db, provider="zoom", payload=payload)


def handle_google_meet_event(db: Session, payload: dict) -> dict:
    return _handle(db, provider="google_meet", payload=payload)


def handle_jitsi_event(db: Session, payload: dict) -> dict:
    return _handle(db, provider="jitsi", payload=payload)


def _handle(db: Session, *, provider: str, payload: dict) -> dict:
    event_type = payload.get("event_type")
    meeting_id = payload.get("meeting_id")
    if not meeting_id or not event_type:
        return {"handled": False, "reason": "missing fields"}

    # The meeting may belong to an event or to a class. Classes are
    # matched first: a class is the more specific binding.
    event_class = _find_class_by_meeting(
        db, provider=provider, meeting_id=meeting_id,
    )
    if event_class:
        return _handle_class(db, event_class=event_class, event_type=event_type,
                             payload=payload)

    event = _find_event_by_meeting(
        db, provider=provider, meeting_id=meeting_id,
    )
    if not event:
        logger.warning(
            "Webhook for unknown meeting provider=%s id=%s",
            provider, meeting_id,
        )
        return {"handled": False, "reason": "event not found"}

    if event_type == "participant_joined":
        user_id = payload.get("participant_user_id")
        if not user_id:
            return {"handled": False, "reason": "no user mapping"}
        att_svc.record_join(
            db,
            event_id=event.id,
            user_id=user_id,
            joined_at=_parse_ts(payload.get("timestamp")),
            provider_participant_ref=payload.get("participant_ref"),
        )
        return {"handled": True, "action": "join"}

    if event_type == "participant_left":
        user_id = payload.get("participant_user_id")
        if not user_id:
            return {"handled": False, "reason": "no user mapping"}
        att_svc.record_leave(
            db,
            event_id=event.id,
            user_id=user_id,
            left_at=_parse_ts(payload.get("timestamp")),
        )
        return {"handled": True, "action": "leave"}

    if event_type == "recording_ready":
        url = payload.get("recording_url")
        if not url:
            return {"handled": False, "reason": "no recording url"}
        rec_svc.register_recording(
            db,
            event_id=event.id,
            url=url,
            recording_type=payload.get("recording_type", "video"),
            provider_recording_id=payload.get("recording_id"),
            duration_seconds=payload.get("recording_duration_seconds"),
        )
        return {"handled": True, "action": "recording"}

    return {"handled": False, "reason": f"unhandled {event_type}"}


def _handle_class(
    db: Session, *, event_class: EventClass, event_type: str, payload: dict,
) -> dict:
    """
    Route a class meeting webhook to the class attendance service.

    The join window is enforced by the class service: a join after the
    window closes is refused, which is the platform's answer to a
    student wandering in forty minutes late.
    """
    user_id = payload.get("participant_user_id")

    if event_type == "participant_joined":
        if not user_id:
            return {"handled": False, "reason": "no user mapping"}
        try:
            class_svc.record_class_join(
                db,
                class_id=event_class.id,
                user_id=user_id,
                joined_at=_parse_ts(payload.get("timestamp")),
                provider_participant_ref=payload.get("participant_ref"),
                via_platform=False,
            )
        except Exception as e:
            logger.info(
                "[webhook.class] join refused for %s: %s",
                event_class.id, getattr(e, "message", e),
            )
            return {"handled": False, "reason": "join window closed"}

        # Materialise the consent bridge for the attendee.
        try:
            consent_svc.ensure_class_consents(db, event_class=event_class)
        except Exception:
            logger.exception(
                "[webhook.class] consent init failed for %s", event_class.id,
            )
        return {"handled": True, "action": "class_join"}

    if event_type == "participant_left":
        if not user_id:
            return {"handled": False, "reason": "no user mapping"}
        class_svc.record_class_leave(
            db,
            class_id=event_class.id,
            user_id=user_id,
            left_at=_parse_ts(payload.get("timestamp")),
        )
        return {"handled": True, "action": "class_leave"}

    # Recordings are stored against events, not classes; a class
    # recording is acknowledged but not persisted here.
    if event_type == "recording_ready":
        return {"handled": True, "action": "class_recording_ack"}

    return {"handled": False, "reason": f"unhandled class {event_type}"}