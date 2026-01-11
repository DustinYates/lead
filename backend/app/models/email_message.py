"""Email message model."""
from sqlalchemy import Column, Integer, String, DateTime, Text, Index, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class EmailMessage(Base):
    """Raw email message stored from Gmail."""

    __tablename__ = "email_messages"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    message_id = Column(String, unique=True, nullable=False, index=True)
    sender = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    received_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    hash = Column(String, unique=True, nullable=False, index=True)  # SHA256 hash for deduplication
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    tenant = relationship("Tenant", back_populates="email_messages")
    leads = relationship("Lead", back_populates="email_message", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_email_message_hash", "hash"),
        Index("idx_email_message_received_at", "received_at"),
        Index("idx_email_messages_tenant_hash", "tenant_id", "hash"),
    )

