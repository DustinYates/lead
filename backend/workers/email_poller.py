"""Email polling worker that processes new emails and creates leads."""
import logging
import time
from typing import Optional

from app.db.session import SessionLocal, init_db
from app.models.email_message import EmailMessage
from app.services.email_ingestion import process_new_emails, GmailService
from app.services.llm_classifier import classify_email, create_lead_from_classification
from app.services.lead_scorer import score_lead, route_lead
from app.services.notification import notify_new_lead
from app.config import settings

logger = logging.getLogger(__name__)

# FCM token for notifications (in production, this would come from user profile/database)
FCM_TOKEN = ""  # Set via environment variable or user profile


def process_email_pipeline(db, email_message: EmailMessage, fcm_token: Optional[str] = None):
    """
    Process a single email through the full pipeline:
    1. Classify with LLM
    2. Create lead record
    3. Score lead
    4. Route and notify if appropriate
    
    Args:
        db: Database session
        email_message: EmailMessage instance
        fcm_token: Optional FCM token for notifications
    """
    try:
        logger.info(f"Processing email {email_message.id}: {email_message.subject[:50]}...")
        
        # Step 1: Classify email with LLM
        classification = classify_email(email_message)
        
        # Step 2: Create lead record
        lead = create_lead_from_classification(db, email_message, classification)
        
        if not lead:
            logger.warning(f"Failed to create lead for email {email_message.id}")
            return
        
        # Step 3: Score lead
        # Note: In production, load business categories/location from config/database
        business_categories = []  # TODO: Load from business profile
        business_location = None  # TODO: Load from business profile
        
        lead = score_lead(
            db,
            lead,
            business_categories=business_categories,
            business_location=business_location,
        )
        
        # Step 4: Route and notify if appropriate
        should_route = route_lead(lead, business_categories, business_location)
        
        if should_route and fcm_token:
            logger.info(f"Routing lead {lead.id} (score: {lead.score:.2f})")
            notify_new_lead(db, lead, fcm_token)
        elif should_route:
            logger.info(f"Lead {lead.id} should be routed but no FCM token configured")
        else:
            logger.info(f"Lead {lead.id} does not meet routing criteria (score: {lead.score:.2f})")
            
    except Exception as e:
        logger.error(f"Error processing email pipeline for {email_message.id}: {e}")
        db.rollback()


def run_polling_cycle():
    """
    Run a single polling cycle:
    1. Poll Gmail for new emails
    2. Process each email through the pipeline
    """
    db = SessionLocal()
    gmail_service = GmailService()
    
    try:
        # Poll for new emails
        processed_count = process_new_emails(db, gmail_service)
        logger.info(f"Processed {processed_count} new emails")
        
        # Get unprocessed email messages (those without leads)
        from sqlalchemy import exists
        from app.models.lead import Lead
        unprocessed = db.query(EmailMessage).filter(
            ~exists().where(Lead.email_message_id == EmailMessage.id)
        ).all()
        
        # Process each unprocessed email
        fcm_token = FCM_TOKEN or settings.fcm_server_key  # Fallback for testing
        for email_message in unprocessed:
            process_email_pipeline(db, email_message, fcm_token)
        
    except Exception as e:
        logger.error(f"Error in polling cycle: {e}")
        db.rollback()
    finally:
        db.close()


def run_worker(interval_seconds: Optional[int] = None):
    """
    Run the email polling worker continuously.
    
    Args:
        interval_seconds: Polling interval in seconds (defaults to config)
    """
    interval = interval_seconds or settings.email_poll_interval
    
    logger.info(f"Starting email polling worker (interval: {interval}s)")
    
    # Initialize database
    init_db()
    
    while True:
        try:
            run_polling_cycle()
        except Exception as e:
            logger.error(f"Error in worker loop: {e}")
        
        # Wait before next poll
        logger.debug(f"Waiting {interval} seconds until next poll...")
        time.sleep(interval)


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run worker
    run_worker()

