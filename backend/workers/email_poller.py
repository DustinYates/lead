"""Email polling worker that processes new emails and creates leads."""
import logging
import time
from typing import Optional

from app.db.session import SessionLocal, init_db
from app.models.email_message import EmailMessage
from app.models.tenant import Tenant
from app.services.email_ingestion import process_new_emails, GmailService
from app.services.llm_classifier import classify_email, create_lead_from_classification
from app.services.lead_scorer import score_lead, route_lead
from app.services.notification import notify_new_lead
from app.services.tenant_config import TenantConfigService
from app.config import settings

logger = logging.getLogger(__name__)

# FCM token for notifications (in production, this would come from user profile/database)
FCM_TOKEN = ""  # Set via environment variable or user profile


def process_email_pipeline(db, email_message: EmailMessage, tenant: Tenant, fcm_token: Optional[str] = None):
    """
    Process a single email through the full pipeline:
    1. Classify with LLM
    2. Create lead record
    3. Score lead
    4. Route and notify if appropriate

    Args:
        db: Database session
        email_message: EmailMessage instance
        tenant: Tenant instance for context
        fcm_token: Optional FCM token for notifications
    """
    try:
        logger.info(f"Processing email {email_message.id} for tenant {tenant.slug}: {email_message.subject[:50]}...")

        # Step 1: Classify email with LLM
        classification = classify_email(email_message)

        # Step 2: Create lead record with tenant context
        lead = create_lead_from_classification(db, email_message, classification, tenant_id=tenant.id)

        if not lead:
            logger.warning(f"Failed to create lead for email {email_message.id}")
            return

        # Step 3: Score lead
        # Note: In production, load business categories/location from tenant config
        business_categories = []  # TODO: Load from tenant profile
        business_location = None  # TODO: Load from tenant profile

        lead = score_lead(
            db,
            lead,
            business_categories=business_categories,
            business_location=business_location,
        )

        # Step 4: Route and notify if appropriate
        should_route = route_lead(lead, business_categories, business_location)

        if should_route and fcm_token:
            logger.info(f"Routing lead {lead.id} for tenant {tenant.slug} (score: {lead.score:.2f})")
            notify_new_lead(db, lead, fcm_token, tenant_id=tenant.id)
        elif should_route:
            logger.info(f"Lead {lead.id} should be routed but no FCM token configured for tenant {tenant.slug}")
        else:
            logger.info(f"Lead {lead.id} does not meet routing criteria (score: {lead.score:.2f})")

    except Exception as e:
        logger.error(f"Error processing email pipeline for {email_message.id}: {e}")
        db.rollback()


def run_polling_cycle_for_tenant(db, tenant: Tenant, config_service: TenantConfigService):
    """
    Run a single polling cycle for a specific tenant.

    Args:
        db: Database session
        tenant: Tenant instance
        config_service: TenantConfigService for getting tenant-specific configs
    """
    try:
        logger.info(f"Polling emails for tenant: {tenant.slug}")

        # Get tenant-specific Gmail configuration
        gmail_config = config_service.get_gmail_config(tenant)

        # Create Gmail service with tenant-specific config
        gmail_service = GmailService(
            client_id=gmail_config["client_id"],
            client_secret=gmail_config["client_secret"],
            refresh_token=gmail_config["refresh_token"],
        )

        # Poll for new emails with tenant context
        processed_count = process_new_emails(db, gmail_service, tenant_id=tenant.id)
        logger.info(f"Processed {processed_count} new emails for tenant {tenant.slug}")

        # Get unprocessed email messages for this tenant (those without leads)
        from sqlalchemy import exists
        from app.models.lead import Lead
        unprocessed = db.query(EmailMessage).filter(
            EmailMessage.tenant_id == tenant.id,
            ~exists().where(Lead.email_message_id == EmailMessage.id)
        ).all()

        # Process each unprocessed email
        fcm_token = FCM_TOKEN or settings.fcm_server_key  # Fallback for testing
        for email_message in unprocessed:
            process_email_pipeline(db, email_message, tenant, fcm_token)

    except Exception as e:
        logger.error(f"Error in polling cycle for tenant {tenant.slug}: {e}")
        db.rollback()


def run_polling_cycle():
    """
    Run a single polling cycle for all active tenants.
    """
    db = SessionLocal()
    config_service = TenantConfigService()

    try:
        # Get all active tenants
        tenants = db.query(Tenant).filter(Tenant.is_active == True).all()

        if not tenants:
            logger.warning("No active tenants found - skipping polling cycle")
            return

        logger.info(f"Starting polling cycle for {len(tenants)} tenant(s)")

        # Process each tenant
        for tenant in tenants:
            try:
                run_polling_cycle_for_tenant(db, tenant, config_service)
            except Exception as e:
                logger.error(f"Error polling tenant {tenant.slug}: {e}")
                continue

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
