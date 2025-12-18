"""Tests for lead scoring service."""
import pytest

from app.models.lead import Lead, Urgency, IntentType, ContactMethod, LeadStatus
from app.services.lead_scorer import (
    calculate_urgency_weight,
    calculate_category_match,
    calculate_proximity_score,
    calculate_lead_score,
)


def test_calculate_urgency_weight():
    """Test urgency weight calculation."""
    assert calculate_urgency_weight(Urgency.LOW) == 0.3
    assert calculate_urgency_weight(Urgency.MEDIUM) == 0.6
    assert calculate_urgency_weight(Urgency.HIGH) == 1.0


def test_calculate_category_match():
    """Test category match calculation."""
    # Perfect match
    assert calculate_category_match(['plumber'], ['plumber']) == 1.0
    
    # Partial match
    assert calculate_category_match(['plumber', 'electrician'], ['plumber']) == 1.0
    
    # No match
    assert calculate_category_match(['plumber'], ['electrician']) == 0.0
    
    # Empty lists
    assert calculate_category_match([], ['plumber']) == 0.5
    assert calculate_category_match(['plumber'], []) == 0.5


def test_calculate_proximity_score():
    """Test proximity score calculation."""
    # Exact match
    assert calculate_proximity_score('San Francisco', 'San Francisco') == 1.0
    
    # Contains match
    assert calculate_proximity_score('San Francisco, CA', 'San Francisco') == 1.0
    
    # City match
    assert calculate_proximity_score('San Francisco, CA', 'San Francisco, California') == 0.8
    
    # No match
    assert calculate_proximity_score('San Francisco', 'New York') == 0.3
    
    # Missing location
    assert calculate_proximity_score(None, 'San Francisco') == 0.5


def test_calculate_lead_score():
    """Test lead score calculation."""
    score = calculate_lead_score(
        confidence=0.8,
        urgency=Urgency.HIGH,
        requested_items=['plumber'],
        location='San Francisco',
        business_categories=['plumber'],
        business_location='San Francisco',
    )
    
    # Should be high score with all components matching
    assert score > 0.8
    assert score <= 1.0
    
    # Low score with no matches
    low_score = calculate_lead_score(
        confidence=0.3,
        urgency=Urgency.LOW,
        requested_items=['electrician'],
        location='New York',
        business_categories=['plumber'],
        business_location='San Francisco',
    )
    
    assert low_score < 0.5

