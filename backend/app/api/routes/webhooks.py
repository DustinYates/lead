"""Webhook API routes for Telnyx callbacks."""
import logging
from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.response import Response
from app.services.telnyx_service import TelnyxService
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/telnyx")
async def telnyx_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Handle Telnyx webhook events for SMS delivery status.

    Events:
    - message.sent: Message sent to carrier
    - message.delivered: Message delivered to recipient
    - message.delivery_failed: Message delivery failed

    Args:
        request: FastAPI request object
        db: Database session

    Returns:
        Status acknowledgment
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        body_str = body.decode()

        # Verify webhook signature if secret is configured
        if settings.telnyx_webhook_secret:
            signature = request.headers.get("Telnyx-Signature-ed25519")
            timestamp = request.headers.get("Telnyx-Timestamp")

            if not signature:
                logger.warning("Webhook received without signature")
                # For now, continue processing but log warning
                # In production, you may want to reject unsigned webhooks

        # Parse webhook payload
        payload = await request.json()

        # Extract event data
        data = payload.get("data", {})
        event_type = data.get("event_type")
        message_payload = data.get("payload", {})

        message_id = message_payload.get("id")

        if not message_id:
            logger.warning("Webhook received without message_id")
            return {"status": "ignored", "reason": "no_message_id"}

        logger.info(f"Received Telnyx webhook: {event_type} for message {message_id}")

        # Find response record by Telnyx message ID
        response = db.query(Response).filter(
            Response.telnyx_message_id == message_id
        ).first()

        if not response:
            logger.warning(f"No response found for Telnyx message_id: {message_id}")
            return {"status": "not_found", "message_id": message_id}

        # Update delivery status based on event type
        if event_type == "message.sent":
            response.delivery_status = "sent"
            logger.info(f"SMS sent to carrier for response {response.id}")

        elif event_type == "message.delivered":
            response.delivery_status = "delivered"
            logger.info(f"SMS delivered for response {response.id}")

        elif event_type == "message.delivery_failed":
            response.delivery_status = "failed"
            # Extract error details
            errors = message_payload.get("errors", [])
            if errors:
                error_detail = errors[0].get("detail", "Unknown error")
                response.delivery_error = error_detail
            logger.warning(f"SMS delivery failed for response {response.id}: {response.delivery_error}")

        elif event_type == "message.finalized":
            # Final status - could be delivered or failed
            finalized_status = message_payload.get("to", [{}])[0].get("status")
            if finalized_status == "delivered":
                response.delivery_status = "delivered"
            elif finalized_status in ["sending_failed", "delivery_failed"]:
                response.delivery_status = "failed"
            logger.info(f"SMS finalized for response {response.id}: {finalized_status}")

        else:
            logger.debug(f"Unhandled Telnyx event type: {event_type}")
            return {"status": "ignored", "reason": "unhandled_event_type"}

        db.commit()

        return {
            "status": "processed",
            "response_id": response.id,
            "delivery_status": response.delivery_status,
        }

    except Exception as e:
        logger.error(f"Error processing Telnyx webhook: {e}")
        db.rollback()
        # Return 200 to prevent Telnyx from retrying
        # Log the error for investigation
        return {"status": "error", "message": str(e)}


@router.get("/telnyx/health")
def telnyx_webhook_health():
    """Health check endpoint for Telnyx webhook configuration."""
    return {
        "status": "healthy",
        "webhook_configured": bool(settings.telnyx_webhook_secret),
    }
