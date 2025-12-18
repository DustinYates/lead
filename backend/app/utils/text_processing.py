"""Text processing utilities."""
import re
import html
from typing import Optional


def normalize_email_body(body: str) -> str:
    """
    Normalize email body text.
    
    Strips HTML, removes signatures, quoted replies, and excessive whitespace.
    
    Args:
        body: Raw email body text
        
    Returns:
        Normalized plain text
    """
    # Decode HTML entities
    text = html.unescape(body)
    
    # Remove HTML tags if present
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove email signatures (common patterns)
    # Split on common signature delimiters
    signature_patterns = [
        r'--\s*\n',  # Standard email signature delimiter
        r'Sent from.*',  # Mobile email signatures
        r'On .* wrote:',  # Quoted replies
        r'From:.*\n.*Sent:.*\n.*To:.*\n.*Subject:.*\n',  # Email headers in body
    ]
    
    for pattern in signature_patterns:
        text = re.split(pattern, text, flags=re.IGNORECASE | re.MULTILINE)[0]
    
    # Remove excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def extract_plain_text_from_html(html_content: str) -> str:
    """
    Extract plain text from HTML content.
    
    Args:
        html_content: HTML string
        
    Returns:
        Plain text extracted from HTML
    """
    # Simple HTML tag removal
    text = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    
    # Decode HTML entities
    text = html.unescape(text)
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

