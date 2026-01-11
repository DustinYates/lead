"""Feedback API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.lead import Lead
from app.models.feedback import Feedback
from app.models.tenant import Tenant
from app.services.auth import get_current_tenant
from app.schemas.response import FeedbackCreate, FeedbackSchema

router = APIRouter()


@router.post("/{lead_id}/feedback", response_model=FeedbackSchema)
def create_feedback(
    lead_id: int,
    feedback_data: FeedbackCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """
    Submit feedback on lead classification.

    Args:
        lead_id: Lead ID
        feedback_data: Feedback data
        tenant: Current tenant (from API key)
        db: Database session

    Returns:
        Created feedback record
    """
    try:
        # Check if lead exists with tenant isolation
        lead = db.query(Lead).filter(
            Lead.id == lead_id,
            Lead.tenant_id == tenant.id
        ).first()

        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        # Check if feedback already exists
        existing_feedback = db.query(Feedback).filter(
            Feedback.lead_id == lead_id,
            Feedback.tenant_id == tenant.id
        ).first()

        if existing_feedback:
            # Update existing feedback
            existing_feedback.is_correct_classification = feedback_data.is_correct_classification
            existing_feedback.notes = feedback_data.notes
            db.commit()
            db.refresh(existing_feedback)
            return FeedbackSchema.model_validate(existing_feedback)

        # Create new feedback
        feedback = Feedback(
            tenant_id=tenant.id,
            lead_id=lead_id,
            is_correct_classification=feedback_data.is_correct_classification,
            notes=feedback_data.notes,
        )

        db.add(feedback)
        db.commit()
        db.refresh(feedback)

        return FeedbackSchema.model_validate(feedback)

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error creating feedback: {str(e)}"
        )
