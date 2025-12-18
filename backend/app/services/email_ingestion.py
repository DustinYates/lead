"""Gmail API email ingestion service."""
import logging
from datetime import datetime
from typing import List, Optional
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from sqlalchemy.orm import Session

from app.config import settings
from app.models.email_message import EmailMessage
from app.services.email_parser import parse_gmail_message
from app.utils.dedupe import generate_email_hash

logger = logging.getLogger(__name__)


class GmailService:
    """Service for interacting with Gmail API."""
    
    def __init__(self):
        """Initialize Gmail service with credentials."""
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Gmail API service with OAuth credentials."""
        try:
            creds = Credentials(
                token=None,
                refresh_token=settings.gmail_refresh_token,
                client_id=settings.gmail_client_id,
                client_secret=settings.gmail_client_secret,
                token_uri="https://oauth2.googleapis.com/token",
            )
            
            # Refresh token if needed
            if not creds.valid:
                creds.refresh(Request())
            
            self.service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail service initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing Gmail service: {e}")
            raise
    
    def list_unread_messages(self, max_results: int = 50) -> List[Dict]:
        """
        List unread messages from inbox.
        
        Args:
            max_results: Maximum number of messages to retrieve
            
        Returns:
            List of message data dictionaries
        """
        try:
            query = 'is:unread'
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            logger.info(f"Found {len(messages)} unread messages")
            return messages
        except Exception as e:
            logger.error(f"Error listing unread messages: {e}")
            raise
    
    def get_message(self, msg_id: str) -> Dict:
        """
        Get full message data by ID.
        
        Args:
            msg_id: Gmail message ID
            
        Returns:
            Full message data dictionary
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=msg_id,
                format='full'
            ).execute()
            return message
        except Exception as e:
            logger.error(f"Error getting message {msg_id}: {e}")
            raise
    
    def mark_as_read(self, msg_id: str):
        """
        Mark message as read.
        
        Args:
            msg_id: Gmail message ID
        """
        try:
            self.service.users().messages().modify(
                userId='me',
                id=msg_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            logger.debug(f"Marked message {msg_id} as read")
        except Exception as e:
            logger.warning(f"Error marking message {msg_id} as read: {e}")


def process_new_emails(db: Session, gmail_service: Optional[GmailService] = None) -> int:
    """
    Poll Gmail inbox for new messages and store them in database.
    
    Args:
        db: Database session
        gmail_service: Optional Gmail service instance (creates new if None)
        
    Returns:
        Number of new emails processed
    """
    if gmail_service is None:
        gmail_service = GmailService()
    
    processed_count = 0
    
    try:
        # Get list of unread messages
        message_list = gmail_service.list_unread_messages()
        
        for msg in message_list:
            msg_id = msg['id']
            
            # Check if message already exists
            existing = db.query(EmailMessage).filter(
                EmailMessage.message_id == msg_id
            ).first()
            
            if existing:
                logger.debug(f"Message {msg_id} already exists, skipping")
                gmail_service.mark_as_read(msg_id)
                continue
            
            # Get full message data
            message_data = gmail_service.get_message(msg_id)
            
            # Parse message
            parsed = parse_gmail_message(message_data)
            
            # Generate deduplication hash
            body_snippet = parsed['body'][:500]
            email_hash = generate_email_hash(
                parsed['sender'],
                parsed['subject'],
                body_snippet
            )
            
            # Check for duplicate by hash
            duplicate = db.query(EmailMessage).filter(
                EmailMessage.hash == email_hash
            ).first()
            
            if duplicate:
                logger.info(f"Duplicate email detected (hash: {email_hash[:16]}...), skipping")
                gmail_service.mark_as_read(msg_id)
                continue
            
            # Parse received date
            received_at = datetime.utcnow()
            if parsed.get('date'):
                try:
                    from email.utils import parsedate_to_datetime
                    received_at = parsedate_to_datetime(parsed['date'])
                except Exception as e:
                    logger.warning(f"Error parsing date '{parsed['date']}': {e}")
            
            # Store email message
            email_message = EmailMessage(
                message_id=parsed['message_id'],
                sender=parsed['sender'],
                subject=parsed['subject'],
                body=parsed['body'],
                received_at=received_at,
                hash=email_hash,
            )
            
            db.add(email_message)
            db.commit()
            db.refresh(email_message)
            
            logger.info(f"Stored new email: {parsed['subject'][:50]}...")
            processed_count += 1
            
            # Mark as read in Gmail
            gmail_service.mark_as_read(msg_id)
        
        return processed_count
        
    except Exception as e:
        logger.error(f"Error processing new emails: {e}")
        db.rollback()
        raise

