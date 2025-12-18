"""Response model."""
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class Response(Base):
    """Owner response to a lead."""
    
    __tablename__ = "responses"
    
    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    response_text = Column(Text, nullable=False)
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
    channel = Column(String, nullable=False)  # 'email', 'copy_paste', etc.
    
    # Relationships
    lead = relationship("Lead", back_populates="responses")

