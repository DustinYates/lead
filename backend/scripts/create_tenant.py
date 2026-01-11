#!/usr/bin/env python3
"""Script to create a new tenant with API key."""
import secrets
import sys
import argparse

# Add parent directory to path for imports
sys.path.insert(0, '/Users/dustinyates/Desktop/lead/backend')

from app.db.session import SessionLocal, init_db
from app.models.tenant import Tenant
from app.services.auth import hash_api_key
from app.services.tenant_config import TenantConfigService


def generate_api_key() -> str:
    """Generate a secure API key."""
    return secrets.token_urlsafe(32)


def create_tenant(
    name: str,
    slug: str,
    telnyx_api_key: str = None,
    telnyx_phone_number: str = None,
    telnyx_messaging_profile_id: str = None,
) -> tuple[Tenant, str]:
    """
    Create a new tenant with an API key.

    Args:
        name: Tenant display name
        slug: URL-safe identifier
        telnyx_api_key: Optional Telnyx API key
        telnyx_phone_number: Optional Telnyx phone number
        telnyx_messaging_profile_id: Optional Telnyx messaging profile ID

    Returns:
        Tuple of (Tenant, plain_api_key)
    """
    db = SessionLocal()
    config_service = TenantConfigService()

    try:
        # Check if slug already exists
        existing = db.query(Tenant).filter(Tenant.slug == slug).first()
        if existing:
            raise ValueError(f"Tenant with slug '{slug}' already exists")

        # Generate API key
        api_key = generate_api_key()
        api_key_hash = hash_api_key(api_key)

        # Create tenant
        tenant = Tenant(
            name=name,
            slug=slug,
            api_key_hash=api_key_hash,
            is_active=True,
        )

        # Set Telnyx configuration if provided
        if telnyx_api_key or telnyx_phone_number or telnyx_messaging_profile_id:
            config_service.set_telnyx_config(
                tenant,
                api_key=telnyx_api_key,
                phone_number=telnyx_phone_number,
                messaging_profile_id=telnyx_messaging_profile_id,
            )

        db.add(tenant)
        db.commit()
        db.refresh(tenant)

        return tenant, api_key

    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description='Create a new tenant')
    parser.add_argument('--name', required=True, help='Tenant display name')
    parser.add_argument('--slug', required=True, help='URL-safe tenant identifier')
    parser.add_argument('--telnyx-api-key', help='Telnyx API key (optional)')
    parser.add_argument('--telnyx-phone', help='Telnyx phone number (optional)')
    parser.add_argument('--telnyx-profile-id', help='Telnyx messaging profile ID (optional)')

    args = parser.parse_args()

    # Initialize database
    init_db()

    try:
        tenant, api_key = create_tenant(
            name=args.name,
            slug=args.slug,
            telnyx_api_key=args.telnyx_api_key,
            telnyx_phone_number=args.telnyx_phone,
            telnyx_messaging_profile_id=args.telnyx_profile_id,
        )

        print(f"\n{'='*60}")
        print("TENANT CREATED SUCCESSFULLY")
        print(f"{'='*60}")
        print(f"  Tenant ID:   {tenant.id}")
        print(f"  Name:        {tenant.name}")
        print(f"  Slug:        {tenant.slug}")
        print(f"  Active:      {tenant.is_active}")
        print(f"{'='*60}")
        print(f"  API Key:     {api_key}")
        print(f"{'='*60}")
        print("\n  IMPORTANT: Save this API key securely!")
        print("  It will be used in the X-API-Key header for all API requests.")
        print("  This key cannot be retrieved again.\n")

        if tenant.telnyx_phone_number:
            print(f"  Telnyx Phone:      {tenant.telnyx_phone_number}")
        if tenant.telnyx_messaging_profile_id:
            print(f"  Telnyx Profile ID: {tenant.telnyx_messaging_profile_id}")

    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error creating tenant: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
