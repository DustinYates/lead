"""Telnyx SMS service for sending messages via Telnyx API."""
import logging
import re
from typing import Optional, Dict

import httpx

from app.models.tenant import Tenant
from app.services.tenant_config import TenantConfigService
from app.config import settings

logger = logging.getLogger(__name__)


class TelnyxService:
    """Service for Telnyx SMS API integration."""

    BASE_URL = "https://api.telnyx.com/v2"

    def __init__(self, tenant: Tenant):
        """
        Initialize Telnyx service for specific tenant.

        Args:
            tenant: Tenant instance with Telnyx configuration

        Raises:
            ValueError: If Telnyx API key or phone number not configured
        """
        config_service = TenantConfigService()
        config = config_service.get_telnyx_config(tenant)

        self.api_key = config["api_key"]
        self.phone_number = config["phone_number"]
        self.messaging_profile_id = config.get("messaging_profile_id")
        self.tenant = tenant

        if not self.api_key:
            raise ValueError(f"Telnyx API key not configured for tenant {tenant.slug}")
        if not self.phone_number:
            raise ValueError(f"Telnyx phone number not configured for tenant {tenant.slug}")

    def _get_headers(self) -> Dict[str, str]:
        """Get API request headers."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def send_sms(
        self,
        to_number: str,
        message: str,
        webhook_url: Optional[str] = None,
    ) -> Dict:
        """
        Send SMS via Telnyx API.

        Args:
            to_number: Recipient phone number (E.164 format preferred)
            message: SMS message text (max 1600 characters)
            webhook_url: Optional webhook URL for delivery receipts

        Returns:
            Telnyx API response with message_id and status

        Raises:
            httpx.HTTPError: If API request fails
            ValueError: If phone number validation fails
        """
        # Validate and format phone number
        is_valid, formatted_number = self.validate_phone_number(to_number)
        if not is_valid:
            raise ValueError(f"Invalid phone number format: {to_number}")

        # Truncate message if too long (SMS limit)
        if len(message) > 1600:
            logger.warning(f"SMS message truncated from {len(message)} to 1600 characters")
            message = message[:1600]

        payload = {
            "from": self.phone_number,
            "to": formatted_number,
            "text": message,
        }

        if self.messaging_profile_id:
            payload["messaging_profile_id"] = self.messaging_profile_id

        if webhook_url:
            payload["webhook_url"] = webhook_url
        elif settings.api_base_url:
            # Default webhook URL for delivery receipts
            payload["webhook_url"] = f"{settings.api_base_url}/api/webhooks/telnyx"

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.BASE_URL}/messages",
                    json=payload,
                    headers=self._get_headers(),
                    timeout=10.0,
                )
                response.raise_for_status()

                data = response.json()
                result = data.get("data", {})

                logger.info(
                    f"SMS sent to {formatted_number} for tenant {self.tenant.slug}, "
                    f"message_id: {result.get('id')}"
                )
                return result

            except httpx.HTTPStatusError as e:
                logger.error(
                    f"Telnyx API error: {e.response.status_code} - {e.response.text}"
                )
                raise
            except httpx.TimeoutException:
                logger.error("Telnyx API timeout")
                raise
            except Exception as e:
                logger.error(f"Error sending SMS via Telnyx: {e}")
                raise

    def validate_phone_number(self, phone_number: str) -> tuple[bool, Optional[str]]:
        """
        Validate and format phone number to E.164 format.

        Args:
            phone_number: Phone number to validate

        Returns:
            Tuple of (is_valid, formatted_number)
        """
        # Remove all non-digit characters except leading +
        if phone_number.startswith('+'):
            digits = '+' + re.sub(r'\D', '', phone_number[1:])
        else:
            digits = re.sub(r'\D', '', phone_number)

        # Check for valid formats
        if digits.startswith('+'):
            # Already has country code
            if len(digits) >= 10:
                return True, digits
        elif len(digits) == 10:
            # US/Canada number without country code
            return True, f"+1{digits}"
        elif len(digits) == 11 and digits[0] == '1':
            # US/Canada number with country code but no +
            return True, f"+{digits}"

        return False, None

    @staticmethod
    def verify_webhook_signature(
        payload: str,
        signature: str,
        webhook_secret: str,
    ) -> bool:
        """
        Verify Telnyx webhook signature.

        Note: Telnyx uses ed25519 signatures. This is a placeholder
        implementation - full implementation requires telnyx SDK or
        ed25519 library.

        Args:
            payload: Raw request body
            signature: Signature from Telnyx-Signature-ed25519 header
            webhook_secret: Webhook signing secret (public key)

        Returns:
            True if signature valid, False otherwise
        """
        # For full implementation, use telnyx SDK or ed25519 library
        # This is a placeholder that should be replaced with proper verification
        if not webhook_secret:
            logger.warning("Webhook signature verification skipped - no secret configured")
            return True

        # TODO: Implement proper ed25519 signature verification
        # For now, we'll log a warning and return True
        logger.warning("Webhook signature verification not fully implemented")
        return True

    async def get_message_status(self, message_id: str) -> Dict:
        """
        Get status of a sent message.

        Args:
            message_id: Telnyx message ID

        Returns:
            Message status from Telnyx API
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/messages/{message_id}",
                headers=self._get_headers(),
                timeout=10.0,
            )
            response.raise_for_status()
            return response.json().get("data", {})
