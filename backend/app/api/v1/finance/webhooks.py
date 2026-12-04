"""
Payment and meeting provider webhooks — Modules 012 and 009.

Each provider has its own endpoint. All verification goes through the
registered provider instance (payment) or a signature check (meeting).

These endpoints are PUBLIC (no auth) but signature-verified.

Payment webhooks (Module 012):
  /webhooks/mpesa
  /webhooks/card
  /webhooks/bank
  /webhooks/manual

Meeting provider webhooks (Module 009):
  /webhooks/meetings/zoom
  /webhooks/meetings/google_meet
  /webhooks/meetings/jitsi
"""
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.financial import (
    Transaction, TXN_SUCCESSFUL, TXN_SETTLED,
    PROVIDER_MPESA, PROVIDER_CARD, PROVIDER_BANK, PROVIDER_MANUAL,
)
from app.services.payment_provider_service import (
    get_provider, PaymentProviderError,
)
from app.services.transaction_service import (
    mark_successful, mark_failed, find_duplicate_transaction,
)
from app.services.fee_service import handle_payment_success
from app.services.refund_service import (
    handle_refund_webhook, auto_refund_duplicate,
)
from app.services.invoice_receipt_service import generate_receipt
from app.services import meeting_webhook_service as meeting_svc
from app.services import event_provider_service as provider_svc

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


logger = logging.getLogger(__name__)


def _process_webhook(
    db: Session, provider_name: str, raw_body: bytes, headers: dict,
) -> dict:
    provider = get_provider(provider_name)

    if not provider.verify_webhook(raw_body, headers):
        logger.warning("[webhook.%s] signature verification failed", provider_name)
        raise HTTPException(401, "Invalid webhook signature.")

    try:
        event = provider.parse_webhook(raw_body)
    except PaymentProviderError as e:
        raise HTTPException(e.status_code, e.message)

    if not event.reference and not event.provider_reference:
        raise HTTPException(400, "Missing reference in webhook.")

    # --- Refund webhook? ---
    # Refund webhooks carry a provider_refund_reference in raw_payload
    raw = event.raw_payload or {}
    if raw.get("event_kind") == "refund":
        refund = handle_refund_webhook(
            db,
            provider_reference=raw.get("provider_refund_reference", ""),
            status=event.status,
            payload=raw,
        )
        if not refund:
            logger.warning("[webhook.%s] refund webhook for unknown ref", provider_name)
        return {"ok": True, "kind": "refund"}

    # --- Payment webhook ---
    txn = None
    if event.reference:
        txn = db.query(Transaction).filter(
            Transaction.reference == event.reference,
        ).first()
    if not txn and event.provider_reference:
        # Some providers (M-Pesa) echo only their own reference back.
        txn = db.query(Transaction).filter(
            Transaction.provider_reference == event.provider_reference,
        ).first()
    if not txn:
        logger.warning(
            "[webhook.%s] unknown reference %s (provider_ref=%s)",
            provider_name, event.reference, event.provider_reference,
        )
        # Ack anyway to prevent provider retries storm
        return {"ok": True, "kind": "unknown_reference"}

    platform_ref = txn.reference

    # Idempotency — already terminal?
    if txn.status in (TXN_SUCCESSFUL, TXN_SETTLED):
        return {"ok": True, "kind": "duplicate_ignored", "status": txn.status}

    # Amount check
    if event.amount and event.amount != txn.amount:
        logger.warning(
            "[webhook.%s] amount mismatch: expected %s, got %s, ref=%s",
            provider_name, txn.amount, event.amount, event.reference,
        )
        mark_failed(
            db, platform_ref,
            reason=f"Amount mismatch (expected {txn.amount}, got {event.amount}).",
            provider_payload=event.raw_payload,
        )
        return {"ok": True, "kind": "amount_mismatch"}

    if event.status == "successful":
        # Check for duplicates BEFORE marking success
        duplicate_of = find_duplicate_transaction(
            db,
            payer_user_id=txn.payer_user_id,
            payer_group_id=txn.payer_group_id,
            transaction_type=txn.transaction_type,
            related_object_id=txn.related_object_id,
            within_minutes=5,
        )

        mark_successful(
            db, platform_ref,
            provider_payload=event.raw_payload,
            provider_reference=event.provider_reference,
        )

        # Generate invoice + receipt
        try:
            generate_receipt(db, txn.id)
        except Exception:
            logger.exception("[webhook] receipt generation failed for %s", txn.id)

        # Fire downstream handler
        try:
            handle_payment_success(db, txn.id, event.reference)
        except Exception:
            logger.exception("[webhook] downstream handler failed for %s", txn.id)

        # Duplicate → auto-refund
        if duplicate_of:
            try:
                auto_refund_duplicate(db, duplicate_of, txn)
            except Exception:
                logger.exception(
                    "[webhook] auto-refund failed for %s (dup of %s)",
                    txn.id, duplicate_of.id,
                )

        return {"ok": True, "kind": "payment_success", "transaction_id": txn.id}

    if event.status == "failed":
        mark_failed(
            db, platform_ref,
            reason=raw.get("reason", "Provider reported failure."),
            provider_payload=event.raw_payload,
        )
        return {"ok": True, "kind": "payment_failure", "transaction_id": txn.id}

    # Pending / unknown status
    return {"ok": True, "kind": "pending", "status": event.status}


# ═════════════════════════════════════════════════════════════════════════
# PAYMENT PROVIDER ENDPOINTS (Module 012)
# ═════════════════════════════════════════════════════════════════════════

@router.post("/mpesa")
async def mpesa_webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    headers = dict(request.headers)
    return _process_webhook(db, PROVIDER_MPESA, raw, headers)


@router.post("/card")
async def card_webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    headers = dict(request.headers)
    return _process_webhook(db, PROVIDER_CARD, raw, headers)


@router.post("/bank")
async def bank_webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    headers = dict(request.headers)
    return _process_webhook(db, PROVIDER_BANK, raw, headers)


@router.post("/manual")
async def manual_webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    headers = dict(request.headers)
    return _process_webhook(db, PROVIDER_MANUAL, raw, headers)


# ═════════════════════════════════════════════════════════════════════════
# MEETING PROVIDER ENDPOINTS (Module 009)
#
# Attendance, recordings, and session lifecycle events are pushed here by
# Zoom, Google Meet, and Jitsi. Each provider sends a different payload
# shape; the meeting_webhook_service normalises them before routing to
# the attendance and recording services.
#
# Every provider payload is signature-verified through
# event_provider_service.verify_webhook before it is trusted. When a
# provider secret is unset the check is skipped with a warning
# (development only) — matching the payment webhook behaviour.
# ═════════════════════════════════════════════════════════════════════════

async def _verified_meeting_payload(request: Request, provider: str) -> dict:
    raw = await request.body()
    if not provider_svc.verify_webhook(provider, raw, dict(request.headers)):
        logger.warning(
            "[webhook.meetings.%s] signature verification failed", provider,
        )
        raise HTTPException(401, "Invalid webhook signature.")
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        raise HTTPException(400, "Invalid JSON payload.")


@router.post("/meetings/zoom")
async def zoom_meeting_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Zoom event webhook.

    Expected payload (already normalised by the caller, or translated
    here from Zoom's native format before dispatch):

      {
        "event_type": "participant_joined" | "participant_left"
                     | "recording_ready",
        "meeting_id": "...",
        "participant_ref": "...",
        "participant_user_id": "...",
        "timestamp": "...",
        "recording_url": "...",
        "recording_type": "video",
        "recording_duration_seconds": 0
      }

    Verified against settings.ZOOM_WEBHOOK_SECRET (HMAC-SHA256).
    """
    payload = await _verified_meeting_payload(request, "zoom")
    return meeting_svc.handle_zoom_event(db, payload)


@router.post("/meetings/google_meet")
async def google_meet_meeting_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Google Meet event webhook. Verified against the Google-issued JWT in
    the Authorization header (GOOGLE_MEET_WEBHOOK_AUDIENCE).
    """
    payload = await _verified_meeting_payload(request, "google_meet")
    return meeting_svc.handle_google_meet_event(db, payload)


@router.post("/meetings/jitsi")
async def jitsi_meeting_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Jitsi event webhook. Verified against the Jitsi shared secret
    (JITSI_WEBHOOK_SECRET).
    """
    payload = await _verified_meeting_payload(request, "jitsi")
    return meeting_svc.handle_jitsi_event(db, payload)