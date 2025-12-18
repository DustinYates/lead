"""Firebase Cloud Messaging (FCM) notification service."""
import logging
from typing import Optional
from pyfcm import FCMNotification
from sqlalchemy.orm import Session

from app.config import settings
from app.models.lead import Lead
from app.models.notification import Notification

logger = logging.getLogger(__name__)


class FCMService:
    """Service for sending push notifications via FCM."""
    
    def __init__(self):
        """Initialize FCM service."""
        self.push_service = None
        if settings.fcm_server_key:
            try:
                self.push_service = FCMNotification(api_key=settings.fcm_server_key)
                logger.info("FCM service initialized successfully")
            except Exception as e:
                logger.error(f"Error initializing FCM service: {e}")
        else:
            logger.warning("FCM server key not configured, notifications disabled")
    
    def send_lead_notification(
        self,
        fcm_token: str,
        lead: Lead,
    ) -> Optional[str]:
        """
        Send push notification for a new lead.
        
        Args:
            fcm_token: FCM registration token for the device
            lead: Lead instance
            
        Returns:
            FCM message ID if successful, None otherwise
        """
        if not self.push_service:
            logger.warning("FCM service not initialized, skipping notification")
            return None
        
        try:
            # Prepare notification data
            title = f"New lead: {', '.join(lead.requested_items[:2]) if lead.requested_items else 'Service request'}"
            body = lead.summary[:100]  # Truncate to 100 chars for notification
            
            # Deep link to lead detail
            deep_link = f"leadapp://lead/{lead.id}"
            
            # Prepare data payload
            data_message = {
                "type": "new_lead",
                "lead_id": str(lead.id),
                "urgency": lead.urgency.value,
                "score": str(lead.score),
                "deep_link": deep_link,
            }
            
            # Send notification
            result = self.push_service.notify_single_device(
                registration_id=fcm_token,
                message_title=title,
                message_body=body,
                data_message=data_message,
                sound="default",
                badge=1,
            )
            
            if result.get('success'):
                message_id = result.get('message_id')
                logger.info(f"Sent notification for lead {lead.id}, message_id: {message_id}")
                return message_id
            else:
                logger.error(f"Failed to send notification: {result}")
                return None
                
        except Exception as e:
            logger.error(f"Error sending notification for lead {lead.id}: {e}")
            return None


# Global FCM service instance
_fcm_service: Optional[FCMService] = None


def get_fcm_service() -> FCMService:
    """Get or create FCM service instance."""
    global _fcm_service
    if _fcm_service is None:
        _fcm_service = FCMService()
    return _fcm_service


def notify_new_lead(
    db: Session,
    lead: Lead,
    fcm_token: str,
) -> Optional[Notification]:
    """
    Send notification for a new lead and create notification record.
    
    Args:
        db: Database session
        lead: Lead instance
        fcm_token: FCM registration token
        
    Returns:
        Created Notification instance or None if failed
    """
    try:
        fcm_service = get_fcm_service()
        message_id = fcm_service.send_lead_notification(fcm_token, lead)
        
        # Create notification record
        notification = Notification(
            lead_id=lead.id,
            fcm_message_id=message_id,
        )
        
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        logger.info(f"Created notification record {notification.id} for lead {lead.id}")
        return notification
        
    except Exception as e:
        logger.error(f"Error creating notification for lead {lead.id}: {e}")
        db.rollback()
        return None

