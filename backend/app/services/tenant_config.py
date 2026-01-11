"""Tenant configuration service for managing tenant-specific settings."""
import logging
from typing import Optional
from cryptography.fernet import Fernet, InvalidToken

from app.models.tenant import Tenant
from app.config import settings

logger = logging.getLogger(__name__)


class TenantConfigService:
    """Service for managing tenant-specific configurations with encryption."""

    def __init__(self):
        """Initialize with encryption key from settings."""
        if settings.encryption_key:
            self.cipher = Fernet(settings.encryption_key.encode())
        else:
            self.cipher = None
            logger.warning("No encryption key configured - tenant secrets will not be encrypted")

    def encrypt(self, value: str) -> str:
        """
        Encrypt sensitive value.

        Args:
            value: Plain text value to encrypt

        Returns:
            Encrypted value as string
        """
        if not self.cipher:
            logger.warning("Encryption not available - storing value as plain text")
            return value
        return self.cipher.encrypt(value.encode()).decode()

    def decrypt(self, encrypted_value: str) -> Optional[str]:
        """
        Decrypt sensitive value.

        Args:
            encrypted_value: Encrypted value to decrypt

        Returns:
            Decrypted value or None if decryption fails
        """
        if not self.cipher:
            return encrypted_value
        try:
            return self.cipher.decrypt(encrypted_value.encode()).decode()
        except InvalidToken:
            logger.error("Failed to decrypt value - invalid token")
            return None

    def get_telnyx_config(self, tenant: Tenant) -> dict:
        """
        Get Telnyx configuration for tenant with fallback to global settings.

        Args:
            tenant: Tenant instance

        Returns:
            Dictionary with Telnyx configuration
        """
        api_key = None
        if tenant.telnyx_api_key_encrypted:
            api_key = self.decrypt(tenant.telnyx_api_key_encrypted)

        return {
            "api_key": api_key or settings.telnyx_api_key,
            "phone_number": tenant.telnyx_phone_number or settings.telnyx_phone_number,
            "messaging_profile_id": (
                tenant.telnyx_messaging_profile_id or settings.telnyx_messaging_profile_id
            ),
        }

    def get_gmail_config(self, tenant: Tenant) -> dict:
        """
        Get Gmail configuration for tenant with fallback to global settings.

        Args:
            tenant: Tenant instance

        Returns:
            Dictionary with Gmail configuration
        """
        client_secret = None
        refresh_token = None

        if tenant.gmail_client_secret_encrypted:
            client_secret = self.decrypt(tenant.gmail_client_secret_encrypted)
        if tenant.gmail_refresh_token_encrypted:
            refresh_token = self.decrypt(tenant.gmail_refresh_token_encrypted)

        return {
            "client_id": tenant.gmail_client_id or settings.gmail_client_id,
            "client_secret": client_secret or settings.gmail_client_secret,
            "refresh_token": refresh_token or settings.gmail_refresh_token,
            "user_email": tenant.gmail_user_email or settings.gmail_user_email,
        }

    def set_telnyx_config(self, tenant: Tenant, api_key: Optional[str] = None,
                          phone_number: Optional[str] = None,
                          messaging_profile_id: Optional[str] = None) -> None:
        """
        Set Telnyx configuration for tenant.

        Args:
            tenant: Tenant instance to update
            api_key: Telnyx API key (will be encrypted)
            phone_number: Telnyx phone number
            messaging_profile_id: Telnyx messaging profile ID
        """
        if api_key:
            tenant.telnyx_api_key_encrypted = self.encrypt(api_key)
        if phone_number:
            tenant.telnyx_phone_number = phone_number
        if messaging_profile_id:
            tenant.telnyx_messaging_profile_id = messaging_profile_id

    def set_gmail_config(self, tenant: Tenant, client_id: Optional[str] = None,
                         client_secret: Optional[str] = None,
                         refresh_token: Optional[str] = None,
                         user_email: Optional[str] = None) -> None:
        """
        Set Gmail configuration for tenant.

        Args:
            tenant: Tenant instance to update
            client_id: Gmail client ID
            client_secret: Gmail client secret (will be encrypted)
            refresh_token: Gmail refresh token (will be encrypted)
            user_email: Gmail user email
        """
        if client_id:
            tenant.gmail_client_id = client_id
        if client_secret:
            tenant.gmail_client_secret_encrypted = self.encrypt(client_secret)
        if refresh_token:
            tenant.gmail_refresh_token_encrypted = self.encrypt(refresh_token)
        if user_email:
            tenant.gmail_user_email = user_email
