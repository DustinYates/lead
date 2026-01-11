"""Response model."""
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.db.base import Base


class ResponseChannel(str, enum.Enum):
    """Response delivery channels."""
    EMAIL = "email"
    COPY_PASTE = "copy_paste"
    SMS = "sms"


class Response(Base):
    """Owner response to a lead."""

    __tablename__ = "responses"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    response_text = Column(Text, nullable=False)
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
    channel = Column(SQLEnum(ResponseChannel), nullable=False)

    # SMS-specific fields
    telnyx_message_id = Column(String(255), nullable=True)  # UUID from Telnyx
    delivery_status = Column(String(50), nullable=True)  # queued, sent, delivered, failed
    delivery_error = Column(Text, nullable=True)

    # Relationships
    tenant = relationship("Tenant", back_populates="responses")
    lead = relationship("Lead", back_populates="responses")

