"""Deduplication utilities."""
import hashlib


def generate_email_hash(sender: str, subject: str, body_snippet: str) -> str:
    """
    Generate SHA256 hash for email deduplication.
    
    Args:
        sender: Email sender address
        subject: Email subject
        body_snippet: First 500 characters of email body
        
    Returns:
        SHA256 hash as hex string
    """
    content = f"{sender}|{subject}|{body_snippet[:500]}"
    return hashlib.sha256(content.encode('utf-8')).hexdigest()

