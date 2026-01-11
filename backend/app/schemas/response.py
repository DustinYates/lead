"""Pydantic schemas for Response API."""
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional

from app.models.response import ResponseChannel


class ResponseCreate(BaseModel):
    """Schema for creating a response."""
    response_text: str = Field(..., min_length=1, max_length=1600)  # SMS limit
    channel: ResponseChannel = Field(
        ...,
        description="Response channel: email, sms, or copy_paste"
    )
    business_signature: Optional[str] = None


class ResponseSchema(BaseModel):
    """Response schema for API responses."""
    id: int
    lead_id: int
    response_text: str
    sent_at: datetime
    channel: ResponseChannel

    # SMS-specific fields
    telnyx_message_id: Optional[str] = None
    delivery_status: Optional[str] = None
    delivery_error: Optional[str] = None

    model_config = {"from_attributes": True}


class ResponseResult(BaseModel):
    """Schema for response result."""
    success: bool
    response_id: Optional[int] = None
    formatted_text: Optional[str] = None  # For copy/paste responses
    message: str


class FeedbackCreate(BaseModel):
    """Schema for creating feedback."""
    is_correct_classification: bool
    notes: Optional[str] = None


class FeedbackSchema(BaseModel):
    """Feedback schema for API responses."""
    id: int
    lead_id: int
    is_correct_classification: bool
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
