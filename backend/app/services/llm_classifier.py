"""LLM classification service using Gemini API."""
import json
import logging
from typing import Dict, Optional
import google.generativeai as genai
from sqlalchemy.orm import Session

from app.config import settings
from app.models.email_message import EmailMessage
from app.models.lead import Lead, IntentType, Urgency, ContactMethod, LeadStatus

logger = logging.getLogger(__name__)

# Initialize Gemini API
genai.configure(api_key=settings.gemini_api_key)


CLASSIFICATION_PROMPT = """You are analyzing an email message to determine if it contains a lead - someone looking to buy or hire services.

Analyze the following email and extract structured information:

Email Subject: {subject}
Email Body: {body}

Return a JSON object with the following structure:
{{
  "is_lead": boolean,  // true if this is a purchase/service request, false otherwise
  "confidence": float,  // 0.0 to 1.0, confidence in the classification
  "intent_type": string,  // One of: "buy_request", "service_request", "recommendation_request", "other"
  "requested_items": array of strings,  // What they're looking for (e.g., ["plumber", "swimming lessons", "bicycle"])
  "location": string or null,  // Geographic location mentioned (city, neighborhood, zip code, etc.)
  "timeframe": string or null,  // When they need it (e.g., "today", "this weekend", "next week", "ASAP")
  "budget_signal": string or null,  // Any budget indicators mentioned (e.g., "budget-friendly", "premium", "$500")
  "urgency": string,  // "low", "medium", or "high"
  "contact_method_hint": string,  // One of: "comment_only", "dm_ok", "phone", "email", "unknown"
  "summary": string  // 1-2 sentence summary of the request
}}

Focus on detecting purchase intent signals like:
- "looking for", "need", "anyone know who does", "recommend", "seeking", "in search of"
- Specific service/product requests
- Time-sensitive language ("today", "ASAP", "urgent")
- Location mentions

Be conservative - only mark as lead if there's clear purchase intent. Avoid:
- General questions or discussions
- Free requests, DIY questions, trade offers (unless explicitly requesting a service)
- Spam or promotional content

Return ONLY valid JSON, no other text."""


def classify_email(email_message: EmailMessage) -> Dict:
    """
    Classify an email message using Gemini API to extract lead information.
    
    Args:
        email_message: EmailMessage database model instance
        
    Returns:
        Dictionary with extracted lead information
    """
    try:
        # Prepare prompt
        prompt = CLASSIFICATION_PROMPT.format(
            subject=email_message.subject,
            body=email_message.body[:5000]  # Limit body length to avoid token limits
        )
        
        # Call Gemini API
        model = genai.GenerativeModel('gemini-pro')
        response = model.generate_content(prompt)
        
        # Extract JSON from response
        response_text = response.text.strip()
        
        # Try to extract JSON if it's wrapped in markdown code blocks
        if '```json' in response_text:
            start = response_text.find('```json') + 7
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()
        elif '```' in response_text:
            start = response_text.find('```') + 3
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()
        
        # Parse JSON
        try:
            classification = json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {e}. Response: {response_text[:200]}")
            # Return default classification on error
            return _default_classification()
        
        # Validate and normalize response
        classification = _normalize_classification(classification)
        
        logger.info(f"Classified email {email_message.id}: is_lead={classification['is_lead']}, confidence={classification['confidence']}")
        
        return classification
        
    except Exception as e:
        logger.error(f"Error classifying email {email_message.id}: {e}")
        return _default_classification()


def _normalize_classification(classification: Dict) -> Dict:
    """
    Normalize and validate classification output.
    
    Args:
        classification: Raw classification dictionary
        
    Returns:
        Normalized classification dictionary
    """
    # Ensure required fields exist with defaults
    normalized = {
        'is_lead': bool(classification.get('is_lead', False)),
        'confidence': float(classification.get('confidence', 0.0)),
        'intent_type': classification.get('intent_type', 'other'),
        'requested_items': classification.get('requested_items', []),
        'location': classification.get('location') or None,
        'timeframe': classification.get('timeframe') or None,
        'budget_signal': classification.get('budget_signal') or None,
        'urgency': classification.get('urgency', 'low'),
        'contact_method_hint': classification.get('contact_method_hint', 'unknown'),
        'summary': classification.get('summary', 'No summary available'),
    }
    
    # Validate intent_type
    valid_intents = ['buy_request', 'service_request', 'recommendation_request', 'other']
    if normalized['intent_type'] not in valid_intents:
        normalized['intent_type'] = 'other'
    
    # Validate urgency
    valid_urgency = ['low', 'medium', 'high']
    if normalized['urgency'] not in valid_urgency:
        normalized['urgency'] = 'low'
    
    # Validate contact_method_hint
    valid_contact = ['comment_only', 'dm_ok', 'phone', 'email', 'unknown']
    if normalized['contact_method_hint'] not in valid_contact:
        normalized['contact_method_hint'] = 'unknown'
    
    # Clamp confidence to 0-1
    normalized['confidence'] = max(0.0, min(1.0, normalized['confidence']))
    
    # Ensure requested_items is a list
    if not isinstance(normalized['requested_items'], list):
        normalized['requested_items'] = []
    
    # Truncate summary if too long
    if len(normalized['summary']) > 500:
        normalized['summary'] = normalized['summary'][:497] + '...'
    
    return normalized


def _default_classification() -> Dict:
    """Return default classification when API call fails."""
    return {
        'is_lead': False,
        'confidence': 0.0,
        'intent_type': 'other',
        'requested_items': [],
        'location': None,
        'timeframe': None,
        'budget_signal': None,
        'urgency': 'low',
        'contact_method_hint': 'unknown',
        'summary': 'Classification failed',
    }


def create_lead_from_classification(
    db: Session,
    email_message: EmailMessage,
    classification: Dict
) -> Optional[Lead]:
    """
    Create a Lead record from classification results.
    
    Args:
        db: Database session
        email_message: EmailMessage instance
        classification: Classification dictionary from LLM
        
    Returns:
        Created Lead instance or None if not a lead
    """
    try:
        # Map intent_type string to enum
        intent_type_map = {
            'buy_request': IntentType.BUY_REQUEST,
            'service_request': IntentType.SERVICE_REQUEST,
            'recommendation_request': IntentType.RECOMMENDATION_REQUEST,
            'other': IntentType.OTHER,
        }
        intent_type = intent_type_map.get(
            classification['intent_type'],
            IntentType.OTHER
        )
        
        # Map urgency string to enum
        urgency_map = {
            'low': Urgency.LOW,
            'medium': Urgency.MEDIUM,
            'high': Urgency.HIGH,
        }
        urgency = urgency_map.get(
            classification['urgency'],
            Urgency.LOW
        )
        
        # Map contact_method_hint string to enum
        contact_map = {
            'comment_only': ContactMethod.COMMENT_ONLY,
            'dm_ok': ContactMethod.DM_OK,
            'phone': ContactMethod.PHONE,
            'email': ContactMethod.EMAIL,
            'unknown': ContactMethod.UNKNOWN,
        }
        contact_method = contact_map.get(
            classification['contact_method_hint'],
            ContactMethod.UNKNOWN
        )
        
        # Create lead record (even if not a lead, store for tracking)
        lead = Lead(
            email_message_id=email_message.id,
            is_lead=classification['is_lead'],
            confidence=classification['confidence'],
            intent_type=intent_type,
            requested_items=classification['requested_items'],
            location=classification['location'],
            timeframe=classification['timeframe'],
            budget_signal=classification['budget_signal'],
            urgency=urgency,
            contact_method_hint=contact_method,
            summary=classification['summary'],
            score=classification['confidence'],  # Initial score, will be updated by scorer
            status=LeadStatus.NEW,
        )
        
        db.add(lead)
        db.commit()
        db.refresh(lead)
        
        logger.info(f"Created lead record {lead.id} for email {email_message.id}")
        return lead
        
    except Exception as e:
        logger.error(f"Error creating lead from classification: {e}")
        db.rollback()
        return None

