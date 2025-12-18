"""Lead model."""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, Enum as SQLEnum, JSON, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.db.base import Base


class IntentType(str, enum.Enum):
    """Lead intent types."""
    BUY_REQUEST = "buy_request"
    SERVICE_REQUEST = "service_request"
    RECOMMENDATION_REQUEST = "recommendation_request"
    OTHER = "other"


class Urgency(str, enum.Enum):
    """Lead urgency levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ContactMethod(str, enum.Enum):
    """Contact method hints."""
    COMMENT_ONLY = "comment_only"
    DM_OK = "dm_ok"
    PHONE = "phone"
    EMAIL = "email"
    UNKNOWN = "unknown"


class LeadStatus(str, enum.Enum):
    """Lead status."""
    NEW = "new"
    VIEWED = "viewed"
    RESPONDED = "responded"
    ARCHIVED = "archived"


class Lead(Base):
    """Extracted lead information."""
    
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    email_message_id = Column(Integer, ForeignKey("email_messages.id"), nullable=False)
    is_lead = Column(Boolean, nullable=False)
    confidence = Column(Float, nullable=False)
    intent_type = Column(SQLEnum(IntentType), nullable=False)
    requested_items = Column(JSON, nullable=True)  # List of strings stored as JSON
    location = Column(String, nullable=True)
    timeframe = Column(String, nullable=True)
    budget_signal = Column(String, nullable=True)
    urgency = Column(SQLEnum(Urgency), nullable=False)
    contact_method_hint = Column(SQLEnum(ContactMethod), nullable=False)
    summary = Column(Text, nullable=False)
    score = Column(Float, nullable=False)
    status = Column(SQLEnum(LeadStatus), nullable=False, default=LeadStatus.NEW)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    email_message = relationship("EmailMessage", back_populates="leads")
    notifications = relationship("Notification", back_populates="lead", cascade="all, delete-orphan")
    responses = relationship("Response", back_populates="lead", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="lead", cascade="all, delete-orphan", uselist=False)

