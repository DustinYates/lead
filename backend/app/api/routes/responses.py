"""Response API routes."""
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.lead import Lead, ContactMethod, LeadStatus
from app.models.response import Response, ResponseChannel
from app.models.tenant import Tenant
from app.services.auth import get_current_tenant
from app.services.telnyx_service import TelnyxService
from app.schemas.response import ResponseCreate, ResponseSchema, ResponseResult
from app.services.email_response import (
    send_email_reply,
    format_response_for_copy_paste,
)
from app.services.email_ingestion import GmailService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/{lead_id}/respond", response_model=ResponseResult)
async def respond_to_lead(
    lead_id: int,
    response_data: ResponseCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """
    Send response to a lead via email, SMS, or copy/paste.

    Args:
        lead_id: Lead ID
        response_data: Response data (text, channel, optional signature)
        tenant: Current tenant (from API key)
        db: Database session

    Returns:
        Response result with success status and formatted text if applicable
    """
    try:
        # Get lead with tenant isolation
        lead = db.query(Lead).filter(
            Lead.id == lead_id,
            Lead.tenant_id == tenant.id
        ).first()

        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        # Determine response channel
        channel = response_data.channel

        if channel == ResponseChannel.SMS:
            # Send SMS via Telnyx
            if not lead.phone_number:
                raise HTTPException(
                    status_code=400,
                    detail="Lead has no phone number for SMS response"
                )

            try:
                telnyx_service = TelnyxService(tenant)
                result = await telnyx_service.send_sms(
                    to_number=lead.phone_number,
                    message=response_data.response_text,
                )

                # Create response record
                response = Response(
                    tenant_id=tenant.id,
                    lead_id=lead.id,
                    response_text=response_data.response_text,
                    channel=ResponseChannel.SMS,
                    telnyx_message_id=result.get("id"),
                    delivery_status="queued",
                )

                db.add(response)

                # Update lead status
                lead.status = LeadStatus.RESPONDED
                db.commit()
                db.refresh(response)

                return ResponseResult(
                    success=True,
                    response_id=response.id,
                    message=f"SMS sent to {lead.phone_number}",
                )

            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
            except Exception as e:
                logger.error(f"Error sending SMS: {e}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to send SMS: {str(e)}"
                )

        elif channel == ResponseChannel.COPY_PASTE:
            # Format for copy/paste
            formatted_text = format_response_for_copy_paste(
                response_data.response_text,
                business_info=None,
            )

            # Create response record
            response = Response(
                tenant_id=tenant.id,
                lead_id=lead.id,
                response_text=response_data.response_text,
                channel=ResponseChannel.COPY_PASTE,
            )

            db.add(response)
            db.commit()
            db.refresh(response)

            return ResponseResult(
                success=True,
                response_id=response.id,
                formatted_text=formatted_text,
                message="Response formatted for copy/paste",
            )

        elif channel == ResponseChannel.EMAIL:
            # Send email reply
            gmail_service = GmailService()
            success = send_email_reply(
                gmail_service,
                lead,
                response_data.response_text,
                business_signature=response_data.business_signature,
            )

            if success:
                # Create response record
                response = Response(
                    tenant_id=tenant.id,
                    lead_id=lead.id,
                    response_text=response_data.response_text,
                    channel=ResponseChannel.EMAIL,
                )

                db.add(response)

                # Update lead status
                lead.status = LeadStatus.RESPONDED
                db.commit()
                db.refresh(response)

                return ResponseResult(
                    success=True,
                    response_id=response.id,
                    message="Response sent via email",
                )
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to send email response"
                )

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid response channel: {channel}"
            )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error sending response: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error sending response: {str(e)}"
        )
