"""Email response service for sending replies via Gmail API."""
import logging
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict
from sqlalchemy.orm import Session

from app.services.email_ingestion import GmailService
from app.models.lead import Lead, ContactMethod, LeadStatus
from app.models.response import Response

logger = logging.getLogger(__name__)


def create_email_message(
    to: str,
    subject: str,
    body: str,
    thread_id: Optional[str] = None,
) -> Dict:
    """
    Create Gmail message object.
    
    Args:
        to: Recipient email address
        subject: Email subject
        body: Email body text
        thread_id: Optional Gmail thread ID for reply
        
    Returns:
        Gmail message dictionary
    """
    message = MIMEText(body)
    message['to'] = to
    message['subject'] = subject
    
    if thread_id:
        message['In-Reply-To'] = thread_id
        message['References'] = thread_id
    
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
    
    message_dict = {
        'raw': raw_message,
    }
    
    if thread_id:
        message_dict['threadId'] = thread_id
    
    return message_dict


def send_email_reply(
    gmail_service: GmailService,
    lead: Lead,
    response_text: str,
    business_signature: Optional[str] = None,
) -> bool:
    """
    Send email reply to original sender via Gmail API.
    
    Args:
        gmail_service: Gmail service instance
        lead: Lead instance
        response_text: Response text to send
        business_signature: Optional business signature to append
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Get original email message
        email_message = lead.email_message
        
        # Extract sender email from "Name <email@example.com>" format
        sender = email_message.sender
        if '<' in sender and '>' in sender:
            sender_email = sender.split('<')[1].split('>')[0]
        else:
            sender_email = sender
        
        # Prepare response body
        full_body = response_text
        if business_signature:
            full_body += f"\n\n--\n{business_signature}"
        
        # Get original subject and create reply subject
        original_subject = email_message.subject
        if not original_subject.lower().startswith('re:'):
            reply_subject = f"Re: {original_subject}"
        else:
            reply_subject = original_subject
        
        # Get thread ID from Gmail message ID (would need to fetch original message)
        # For MVP, we'll create a new message (threading can be improved in Phase 1)
        thread_id = None
        
        # Create message
        message = create_email_message(
            to=sender_email,
            subject=reply_subject,
            body=full_body,
            thread_id=thread_id,
        )
        
        # Send message
        sent_message = gmail_service.service.users().messages().send(
            userId='me',
            body=message
        ).execute()
        
        logger.info(f"Sent email reply for lead {lead.id}, message_id: {sent_message['id']}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending email reply for lead {lead.id}: {e}")
        return False


def format_response_for_copy_paste(
    response_text: str,
    business_info: Optional[Dict] = None,
) -> str:
    """
    Format response text for copy/paste (for comment-only leads).
    
    Args:
        response_text: Response text
        business_info: Optional business information dict (name, phone, email, etc.)
        
    Returns:
        Formatted text ready for copy/paste
    """
    formatted = response_text
    
    if business_info:
        contact_info = []
        if business_info.get('phone'):
            contact_info.append(f"Phone: {business_info['phone']}")
        if business_info.get('email'):
            contact_info.append(f"Email: {business_info['email']}")
        if business_info.get('website'):
            contact_info.append(f"Website: {business_info['website']}")
        
        if contact_info:
            formatted += "\n\n"
            formatted += "\n".join(contact_info)
    
    return formatted


def create_response_record(
    db: Session,
    lead: Lead,
    response_text: str,
    channel: str,
) -> Response:
    """
    Create response record in database.
    
    Args:
        db: Database session
        lead: Lead instance
        response_text: Response text sent
        channel: Response channel ('email', 'copy_paste', etc.)
        
    Returns:
        Created Response instance
    """
    try:
        response = Response(
            lead_id=lead.id,
            response_text=response_text,
            channel=channel,
        )
        
        db.add(response)
        db.commit()
        db.refresh(response)
        
        # Update lead status
        lead.status = LeadStatus.RESPONDED
        db.commit()
        
        logger.info(f"Created response record {response.id} for lead {lead.id}")
        return response
        
    except Exception as e:
        logger.error(f"Error creating response record: {e}")
        db.rollback()
        raise

