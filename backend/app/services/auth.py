"""Authentication service for multi-tenant API key authentication."""
import logging
from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from passlib.context import CryptContext

from app.db.session import get_db
from app.models.tenant import Tenant

logger = logging.getLogger(__name__)

# Password context for API key hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_api_key(api_key_hash: str, plain_api_key: str) -> bool:
    """
    Verify API key against hash.

    Args:
        api_key_hash: Bcrypt hash of API key
        plain_api_key: Plain text API key to verify

    Returns:
        True if API key matches hash, False otherwise
    """
    return pwd_context.verify(plain_api_key, api_key_hash)


def hash_api_key(api_key: str) -> str:
    """
    Hash API key for storage.

    Args:
        api_key: Plain text API key

    Returns:
        Bcrypt hash of API key
    """
    return pwd_context.hash(api_key)


async def get_current_tenant(
    x_api_key: str = Header(..., alias="X-API-Key"),
    db: Session = Depends(get_db)
) -> Tenant:
    """
    Extract and validate tenant from API key header.

    Args:
        x_api_key: API key from X-API-Key header
        db: Database session

    Returns:
        Tenant instance

    Raises:
        HTTPException: If API key invalid or tenant inactive
    """
    # Query all active tenants
    tenants = db.query(Tenant).filter(Tenant.is_active == True).all()

    for tenant in tenants:
        if verify_api_key(tenant.api_key_hash, x_api_key):
            logger.debug(f"Authenticated tenant: {tenant.slug}")
            return tenant

    logger.warning("Invalid API key attempted")
    raise HTTPException(
        status_code=401,
        detail="Invalid API key",
        headers={"WWW-Authenticate": "ApiKey"},
    )


def get_optional_tenant(
    x_api_key: str = Header(None, alias="X-API-Key"),
    db: Session = Depends(get_db)
) -> Tenant | None:
    """
    Optional tenant authentication - returns None if no API key provided.
    Useful for backwards compatibility during migration.

    Args:
        x_api_key: Optional API key from X-API-Key header
        db: Database session

    Returns:
        Tenant instance or None
    """
    if not x_api_key:
        return None

    tenants = db.query(Tenant).filter(Tenant.is_active == True).all()

    for tenant in tenants:
        if verify_api_key(tenant.api_key_hash, x_api_key):
            return tenant

    return None
