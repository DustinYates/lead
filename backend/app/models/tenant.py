"""Tenant model for multi-tenancy support."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class Tenant(Base):
    """Multi-tenant organization."""

    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    api_key_hash = Column(String(255), unique=True, nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Optional tenant-specific Telnyx config
    telnyx_api_key_encrypted = Column(Text, nullable=True)
    telnyx_phone_number = Column(String(20), nullable=True)
    telnyx_messaging_profile_id = Column(String(255), nullable=True)

    # Optional tenant-specific Gmail config
    gmail_client_id = Column(Text, nullable=True)
    gmail_client_secret_encrypted = Column(Text, nullable=True)
    gmail_refresh_token_encrypted = Column(Text, nullable=True)
    gmail_user_email = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    leads = relationship("Lead", back_populates="tenant", cascade="all, delete-orphan")
    email_messages = relationship("EmailMessage", back_populates="tenant", cascade="all, delete-orphan")
    responses = relationship("Response", back_populates="tenant", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="tenant", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="tenant", cascade="all, delete-orphan")
