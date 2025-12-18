"""Response API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.lead import Lead, ContactMethod, LeadStatus
from app.schemas.response import ResponseCreate, ResponseSchema, ResponseResult
from app.services.email_response import (
    send_email_reply,
    format_response_for_copy_paste,
    create_response_record,
)
from app.services.email_ingestion import GmailService

router = APIRouter()


@router.post("/{lead_id}/respond", response_model=ResponseResult)
def respond_to_lead(
    lead_id: int,
    response_data: ResponseCreate,
    db: Session = Depends(get_db),
):
    """
    Send response to a lead.
    
    Args:
        lead_id: Lead ID
        response_data: Response data (text and optional signature)
        db: Database session
        
    Returns:
        Response result with success status and formatted text if applicable
    """
    try:
        # Get lead
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")
        
        # Determine response channel based on contact method
        if lead.contact_method_hint == ContactMethod.COMMENT_ONLY:
            # Format for copy/paste
            formatted_text = format_response_for_copy_paste(
                response_data.response_text,
                business_info=None,  # Could be loaded from business profile
            )
            
            # Create response record
            response = create_response_record(
                db,
                lead,
                response_data.response_text,
                channel="copy_paste",
            )
            
            return ResponseResult(
                success=True,
                response_id=response.id,
                formatted_text=formatted_text,
                message="Response formatted for copy/paste",
            )
        else:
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
                response = create_response_record(
                    db,
                    lead,
                    response_data.response_text,
                    channel="email",
                )
                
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
                
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error sending response: {str(e)}"
        )

