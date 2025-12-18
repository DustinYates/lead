"""Tests for LLM classifier service."""
import pytest
from unittest.mock import Mock, patch

from app.models.email_message import EmailMessage
from app.services.llm_classifier import (
    classify_email,
    _normalize_classification,
    _default_classification,
)


def test_normalize_classification():
    """Test classification normalization."""
    raw = {
        'is_lead': True,
        'confidence': 0.85,
        'intent_type': 'service_request',
        'requested_items': ['plumber', 'plumbing'],
        'location': 'San Francisco',
        'timeframe': 'ASAP',
        'budget_signal': None,
        'urgency': 'high',
        'contact_method_hint': 'email',
        'summary': 'Looking for a plumber',
    }
    
    normalized = _normalize_classification(raw)
    
    assert normalized['is_lead'] is True
    assert normalized['confidence'] == 0.85
    assert normalized['intent_type'] == 'service_request'
    assert len(normalized['requested_items']) == 2


def test_normalize_classification_invalid_values():
    """Test normalization with invalid values."""
    raw = {
        'is_lead': True,
        'confidence': 1.5,  # Invalid, should be clamped
        'intent_type': 'invalid_type',  # Should default to 'other'
        'urgency': 'invalid',  # Should default to 'low'
        'contact_method_hint': 'invalid',  # Should default to 'unknown'
        'requested_items': 'not a list',  # Should become empty list
        'summary': 'A' * 1000,  # Should be truncated
    }
    
    normalized = _normalize_classification(raw)
    
    assert normalized['confidence'] == 1.0  # Clamped
    assert normalized['intent_type'] == 'other'
    assert normalized['urgency'] == 'low'
    assert normalized['contact_method_hint'] == 'unknown'
    assert isinstance(normalized['requested_items'], list)
    assert len(normalized['summary']) <= 500


def test_default_classification():
    """Test default classification."""
    default = _default_classification()
    
    assert default['is_lead'] is False
    assert default['confidence'] == 0.0
    assert default['intent_type'] == 'other'
    assert default['urgency'] == 'low'


@pytest.mark.skip(reason="Requires actual API key")
def test_classify_email_integration():
    """Integration test for email classification (requires API key)."""
    email_message = EmailMessage(
        id=1,
        message_id='test123',
        sender='test@example.com',
        subject='Looking for a plumber',
        body='I need a plumber for my house in San Francisco ASAP.',
        hash='testhash',
    )
    
    classification = classify_email(email_message)
    
    assert 'is_lead' in classification
    assert 'confidence' in classification
    assert 'intent_type' in classification
    assert 'summary' in classification

