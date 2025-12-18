"""Lead scoring and routing service."""
import logging
from typing import List, Optional
from sqlalchemy.orm import Session

from app.config import settings
from app.models.lead import Lead, Urgency

logger = logging.getLogger(__name__)


def calculate_urgency_weight(urgency: Urgency) -> float:
    """
    Convert urgency enum to numeric weight.
    
    Args:
        urgency: Urgency enum value
        
    Returns:
        Weight value between 0.0 and 1.0
    """
    urgency_weights = {
        Urgency.LOW: 0.3,
        Urgency.MEDIUM: 0.6,
        Urgency.HIGH: 1.0,
    }
    return urgency_weights.get(urgency, 0.3)


def calculate_category_match(requested_items: List[str], business_categories: List[str]) -> float:
    """
    Calculate category match score based on requested items vs business categories.
    
    Args:
        requested_items: List of items/services requested
        business_categories: List of business category keywords
        
    Returns:
        Match score between 0.0 and 1.0
    """
    if not requested_items or not business_categories:
        return 0.5  # Default neutral score
    
    # Normalize to lowercase for comparison
    requested_lower = [item.lower() for item in requested_items]
    categories_lower = [cat.lower() for cat in business_categories]
    
    # Check for matches
    matches = 0
    for requested in requested_lower:
        for category in categories_lower:
            if category in requested or requested in category:
                matches += 1
                break
    
    # Return match ratio
    return min(1.0, matches / len(requested_items)) if requested_items else 0.5


def calculate_proximity_score(location: Optional[str], business_location: Optional[str]) -> float:
    """
    Calculate proximity score based on location matching.
    
    This is a simple implementation. In production, you might use geocoding
    and distance calculation.
    
    Args:
        location: Lead location string
        business_location: Business location string
        
    Returns:
        Proximity score between 0.0 and 1.0
    """
    if not location or not business_location:
        return 0.5  # Default neutral score
    
    location_lower = location.lower()
    business_lower = business_location.lower()
    
    # Check if locations overlap (simple string matching)
    if business_lower in location_lower or location_lower in business_lower:
        return 1.0
    
    # Extract city names (simple heuristic)
    location_parts = location_lower.split(',')
    business_parts = business_lower.split(',')
    
    # Check for city match
    if location_parts and business_parts:
        location_city = location_parts[0].strip()
        business_city = business_parts[0].strip()
        if location_city == business_city:
            return 0.8
    
    return 0.3  # Low score for no match


def calculate_lead_score(
    confidence: float,
    urgency: Urgency,
    requested_items: List[str],
    location: Optional[str],
    business_categories: Optional[List[str]] = None,
    business_location: Optional[str] = None,
) -> float:
    """
    Calculate lead score using weighted formula.
    
    Formula: (confidence * 0.4) + (urgency_weight * 0.3) + (category_match * 0.2) + (proximity * 0.1)
    
    Args:
        confidence: LLM confidence score (0.0-1.0)
        urgency: Urgency level
        requested_items: List of requested items/services
        location: Lead location
        business_categories: Optional list of business category keywords
        business_location: Optional business location
        
    Returns:
        Lead score between 0.0 and 1.0
    """
    # Component scores
    confidence_score = confidence * 0.4
    urgency_weight = calculate_urgency_weight(urgency) * 0.3
    category_match = calculate_category_match(
        requested_items,
        business_categories or []
    ) * 0.2
    proximity = calculate_proximity_score(location, business_location) * 0.1
    
    # Calculate total score
    total_score = confidence_score + urgency_weight + category_match + proximity
    
    # Ensure score is between 0 and 1
    return max(0.0, min(1.0, total_score))


def score_lead(
    db: Session,
    lead: Lead,
    business_categories: Optional[List[str]] = None,
    business_location: Optional[str] = None,
) -> Lead:
    """
    Calculate and update lead score.
    
    Args:
        db: Database session
        lead: Lead instance to score
        business_categories: Optional business category keywords
        business_location: Optional business location
        
    Returns:
        Updated Lead instance
    """
    try:
        # Calculate score
        score = calculate_lead_score(
            confidence=lead.confidence,
            urgency=lead.urgency,
            requested_items=lead.requested_items or [],
            location=lead.location,
            business_categories=business_categories,
            business_location=business_location,
        )
        
        # Update lead score
        lead.score = score
        db.commit()
        db.refresh(lead)
        
        logger.info(f"Updated lead {lead.id} score to {score:.2f}")
        return lead
        
    except Exception as e:
        logger.error(f"Error scoring lead {lead.id}: {e}")
        db.rollback()
        raise


def route_lead(
    lead: Lead,
    business_categories: Optional[List[str]] = None,
    business_location: Optional[str] = None,
) -> bool:
    """
    Determine if lead should be routed to business owner based on score and filters.
    
    Args:
        lead: Lead instance
        business_categories: Optional business category keywords for filtering
        business_location: Optional business location for filtering
        
    Returns:
        True if lead should be routed, False otherwise
    """
    # Must be classified as a lead
    if not lead.is_lead:
        return False
    
    # Score must exceed threshold
    if lead.score < settings.lead_score_threshold:
        return False
    
    # Optional: Additional routing rules based on categories/location
    # For MVP, we route all leads above threshold
    # In Phase 1, we can add category/location filtering here
    
    return True

