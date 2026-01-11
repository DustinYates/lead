"""Pydantic schemas for Lead API."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.models.lead import IntentType, Urgency, ContactMethod, LeadStatus


class LeadBase(BaseModel):
    """Base lead schema."""
    is_lead: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    intent_type: IntentType
    requested_items: List[str] = []
    location: Optional[str] = None
    timeframe: Optional[str] = None
    budget_signal: Optional[str] = None
    urgency: Urgency
    contact_method_hint: ContactMethod
    summary: str
    score: float = Field(..., ge=0.0, le=1.0)
    status: LeadStatus
    phone_number: Optional[str] = None  # E.164 format for SMS


class EmailMessageSchema(BaseModel):
    """Email message schema."""
    id: int
    message_id: str
    sender: str
    subject: str
    body: str
    received_at: datetime

    model_config = {"from_attributes": True}


class LeadSchema(LeadBase):
    """Lead schema for API responses."""
    id: int
    email_message_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    email_message: Optional[EmailMessageSchema] = None

    model_config = {"from_attributes": True}


class LeadListSchema(BaseModel):
    """Schema for lead list response."""
    leads: List[LeadSchema]
    total: int
    page: int
    page_size: int


class LeadDetailSchema(LeadSchema):
    """Detailed lead schema with full email content."""
    pass


class LeadFilters(BaseModel):
    """Lead filtering options."""
    status: Optional[LeadStatus] = None
    urgency: Optional[Urgency] = None
    min_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    max_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_lead: Optional[bool] = None
