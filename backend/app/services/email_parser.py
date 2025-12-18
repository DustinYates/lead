"""Email parsing and normalization service."""
import base64
import email
from email.header import decode_header
from typing import Optional, Dict
import logging

from app.utils.text_processing import normalize_email_body, extract_plain_text_from_html

logger = logging.getLogger(__name__)


def decode_mime_header(header_value: str) -> str:
    """
    Decode MIME-encoded email header.
    
    Args:
        header_value: Raw header value
        
    Returns:
        Decoded string
    """
    if not header_value:
        return ""
    
    decoded_parts = decode_header(header_value)
    decoded_string = ""
    
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            try:
                decoded_string += part.decode(encoding or 'utf-8')
            except (UnicodeDecodeError, LookupError):
                decoded_string += part.decode('utf-8', errors='replace')
        else:
            decoded_string += part
    
    return decoded_string


def extract_email_body(message_data: Dict) -> str:
    """
    Extract plain text body from Gmail message.
    
    Args:
        message_data: Gmail API message data
        
    Returns:
        Plain text body
    """
    payload = message_data.get('payload', {})
    body_text = ""
    
    # Handle multipart messages
    parts = payload.get('parts', [])
    if parts:
        for part in parts:
            mime_type = part.get('mimeType', '')
            body_data = part.get('body', {}).get('data')
            
            if mime_type == 'text/plain' and body_data:
                try:
                    decoded_data = base64.urlsafe_b64decode(body_data)
                    body_text = decoded_data.decode('utf-8')
                    break
                except Exception as e:
                    logger.warning(f"Error decoding plain text part: {e}")
            elif mime_type == 'text/html' and body_data and not body_text:
                # Fallback to HTML if no plain text
                try:
                    decoded_data = base64.urlsafe_b64decode(body_data)
                    html_content = decoded_data.decode('utf-8')
                    body_text = extract_plain_text_from_html(html_content)
                except Exception as e:
                    logger.warning(f"Error decoding HTML part: {e}")
    else:
        # Single part message
        body_data = payload.get('body', {}).get('data')
        mime_type = payload.get('mimeType', '')
        
        if body_data:
            try:
                decoded_data = base64.urlsafe_b64decode(body_data)
                if mime_type == 'text/html':
                    html_content = decoded_data.decode('utf-8')
                    body_text = extract_plain_text_from_html(html_content)
                else:
                    body_text = decoded_data.decode('utf-8')
            except Exception as e:
                logger.warning(f"Error decoding body: {e}")
    
    return normalize_email_body(body_text)


def parse_gmail_message(message_data: Dict) -> Dict[str, str]:
    """
    Parse Gmail message data into structured format.
    
    Args:
        message_data: Gmail API message data
        
    Returns:
        Dictionary with parsed fields: message_id, sender, subject, body
    """
    headers = message_data.get('payload', {}).get('headers', [])
    header_dict = {h['name'].lower(): h['value'] for h in headers}
    
    message_id = message_data.get('id', '')
    sender = header_dict.get('from', '')
    subject = decode_mime_header(header_dict.get('subject', ''))
    body = extract_email_body(message_data)
    
    # Extract date if available
    date_str = header_dict.get('date', '')
    
    return {
        'message_id': message_id,
        'sender': sender,
        'subject': subject,
        'body': body,
        'date': date_str,
    }

