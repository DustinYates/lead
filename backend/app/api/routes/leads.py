"""Lead API routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from app.db.session import get_db
from app.models.lead import Lead, LeadStatus, Urgency
from app.models.tenant import Tenant
from app.services.auth import get_current_tenant
from app.schemas.lead import (
    LeadSchema,
    LeadListSchema,
    LeadDetailSchema,
    LeadFilters,
)

router = APIRouter()


@router.get("/", response_model=LeadListSchema)
def list_leads(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[LeadStatus] = None,
    urgency: Optional[Urgency] = None,
    min_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    max_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    is_lead: Optional[bool] = None,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """
    List leads with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        status: Filter by lead status
        urgency: Filter by urgency level
        min_score: Minimum lead score
        max_score: Maximum lead score
        is_lead: Filter by is_lead boolean
        tenant: Current tenant (from API key)
        db: Database session

    Returns:
        Paginated list of leads
    """
    try:
        # Build query with tenant isolation
        query = db.query(Lead).filter(Lead.tenant_id == tenant.id)

        # Apply filters
        if status:
            query = query.filter(Lead.status == status)
        if urgency:
            query = query.filter(Lead.urgency == urgency)
        if min_score is not None:
            query = query.filter(Lead.score >= min_score)
        if max_score is not None:
            query = query.filter(Lead.score <= max_score)
        if is_lead is not None:
            query = query.filter(Lead.is_lead == is_lead)

        # Order by created_at descending (newest first)
        query = query.order_by(Lead.created_at.desc())

        # Get total count
        total = query.count()

        # Apply pagination
        offset = (page - 1) * page_size
        leads = query.offset(offset).limit(page_size).all()

        return LeadListSchema(
            leads=[LeadSchema.model_validate(lead) for lead in leads],
            total=total,
            page=page,
            page_size=page_size,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching leads: {str(e)}")


@router.get("/{lead_id}", response_model=LeadDetailSchema)
def get_lead(
    lead_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """
    Get lead details by ID.

    Args:
        lead_id: Lead ID
        tenant: Current tenant (from API key)
        db: Database session

    Returns:
        Lead detail with email message
    """
    try:
        lead = db.query(Lead).filter(
            Lead.id == lead_id,
            Lead.tenant_id == tenant.id
        ).first()

        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        return LeadDetailSchema.model_validate(lead)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching lead: {str(e)}")


@router.patch("/{lead_id}/status")
def update_lead_status(
    lead_id: int,
    status: LeadStatus,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """
    Update lead status.

    Args:
        lead_id: Lead ID
        status: New status
        tenant: Current tenant (from API key)
        db: Database session

    Returns:
        Updated lead
    """
    try:
        lead = db.query(Lead).filter(
            Lead.id == lead_id,
            Lead.tenant_id == tenant.id
        ).first()

        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        lead.status = status
        db.commit()
        db.refresh(lead)

        return LeadSchema.model_validate(lead)
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error updating lead status: {str(e)}")
