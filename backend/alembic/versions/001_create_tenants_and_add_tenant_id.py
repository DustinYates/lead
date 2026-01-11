"""Create tenants table and add tenant_id to all tables.

Revision ID: 001
Revises:
Create Date: 2025-01-05
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create tenants table
    op.create_table(
        'tenants',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('slug', sa.String(length=100), nullable=False),
        sa.Column('api_key_hash', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('telnyx_api_key_encrypted', sa.Text(), nullable=True),
        sa.Column('telnyx_phone_number', sa.String(length=20), nullable=True),
        sa.Column('telnyx_messaging_profile_id', sa.String(length=255), nullable=True),
        sa.Column('gmail_client_id', sa.Text(), nullable=True),
        sa.Column('gmail_client_secret_encrypted', sa.Text(), nullable=True),
        sa.Column('gmail_refresh_token_encrypted', sa.Text(), nullable=True),
        sa.Column('gmail_user_email', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tenants_id'), 'tenants', ['id'], unique=False)
    op.create_index(op.f('ix_tenants_slug'), 'tenants', ['slug'], unique=True)
    op.create_index(op.f('ix_tenants_api_key_hash'), 'tenants', ['api_key_hash'], unique=True)

    # Add tenant_id to email_messages (nullable first)
    op.add_column('email_messages', sa.Column('tenant_id', sa.Integer(), nullable=True))

    # Add tenant_id to leads (nullable first)
    op.add_column('leads', sa.Column('tenant_id', sa.Integer(), nullable=True))
    op.add_column('leads', sa.Column('phone_number', sa.String(length=20), nullable=True))

    # Add tenant_id to responses (nullable first)
    op.add_column('responses', sa.Column('tenant_id', sa.Integer(), nullable=True))
    op.add_column('responses', sa.Column('telnyx_message_id', sa.String(length=255), nullable=True))
    op.add_column('responses', sa.Column('delivery_status', sa.String(length=50), nullable=True))
    op.add_column('responses', sa.Column('delivery_error', sa.Text(), nullable=True))

    # Add tenant_id to notifications (nullable first)
    op.add_column('notifications', sa.Column('tenant_id', sa.Integer(), nullable=True))

    # Add tenant_id to feedback (nullable first)
    op.add_column('feedback', sa.Column('tenant_id', sa.Integer(), nullable=True))

    # Create default tenant for existing data
    op.execute("""
        INSERT INTO tenants (name, slug, api_key_hash, is_active)
        VALUES ('Default Tenant', 'default', '$2b$12$default_hash_placeholder', true)
    """)

    # Get the default tenant ID and update all existing records
    op.execute("""
        UPDATE email_messages SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
        WHERE tenant_id IS NULL
    """)
    op.execute("""
        UPDATE leads SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
        WHERE tenant_id IS NULL
    """)
    op.execute("""
        UPDATE responses SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
        WHERE tenant_id IS NULL
    """)
    op.execute("""
        UPDATE notifications SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
        WHERE tenant_id IS NULL
    """)
    op.execute("""
        UPDATE feedback SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
        WHERE tenant_id IS NULL
    """)

    # Now make tenant_id NOT NULL
    op.alter_column('email_messages', 'tenant_id', nullable=False)
    op.alter_column('leads', 'tenant_id', nullable=False)
    op.alter_column('responses', 'tenant_id', nullable=False)
    op.alter_column('notifications', 'tenant_id', nullable=False)
    op.alter_column('feedback', 'tenant_id', nullable=False)

    # Add foreign key constraints
    op.create_foreign_key('fk_email_messages_tenant_id', 'email_messages', 'tenants', ['tenant_id'], ['id'])
    op.create_foreign_key('fk_leads_tenant_id', 'leads', 'tenants', ['tenant_id'], ['id'])
    op.create_foreign_key('fk_responses_tenant_id', 'responses', 'tenants', ['tenant_id'], ['id'])
    op.create_foreign_key('fk_notifications_tenant_id', 'notifications', 'tenants', ['tenant_id'], ['id'])
    op.create_foreign_key('fk_feedback_tenant_id', 'feedback', 'tenants', ['tenant_id'], ['id'])

    # Create indexes
    op.create_index('ix_email_messages_tenant_id', 'email_messages', ['tenant_id'], unique=False)
    op.create_index('ix_leads_tenant_id', 'leads', ['tenant_id'], unique=False)
    op.create_index('ix_leads_phone_number', 'leads', ['phone_number'], unique=False)
    op.create_index('ix_responses_tenant_id', 'responses', ['tenant_id'], unique=False)
    op.create_index('ix_notifications_tenant_id', 'notifications', ['tenant_id'], unique=False)
    op.create_index('ix_feedback_tenant_id', 'feedback', ['tenant_id'], unique=False)

    # Create composite indexes for better query performance
    op.create_index('idx_leads_tenant_created', 'leads', ['tenant_id', 'created_at'], unique=False)
    op.create_index('idx_leads_tenant_status', 'leads', ['tenant_id', 'status'], unique=False)
    op.create_index('idx_email_messages_tenant_hash', 'email_messages', ['tenant_id', 'hash'], unique=False)

    # Update response channel column to use enum
    # First, create the enum type
    op.execute("CREATE TYPE responsechannel AS ENUM ('email', 'copy_paste', 'sms')")

    # Convert existing channel values
    op.execute("""
        UPDATE responses SET channel = 'email' WHERE channel = 'email';
        UPDATE responses SET channel = 'copy_paste' WHERE channel = 'copy_paste';
    """)

    # Alter the column to use the enum
    op.execute("""
        ALTER TABLE responses
        ALTER COLUMN channel TYPE responsechannel
        USING channel::responsechannel
    """)


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_email_messages_tenant_hash', table_name='email_messages')
    op.drop_index('idx_leads_tenant_status', table_name='leads')
    op.drop_index('idx_leads_tenant_created', table_name='leads')
    op.drop_index('ix_feedback_tenant_id', table_name='feedback')
    op.drop_index('ix_notifications_tenant_id', table_name='notifications')
    op.drop_index('ix_responses_tenant_id', table_name='responses')
    op.drop_index('ix_leads_phone_number', table_name='leads')
    op.drop_index('ix_leads_tenant_id', table_name='leads')
    op.drop_index('ix_email_messages_tenant_id', table_name='email_messages')

    # Drop foreign keys
    op.drop_constraint('fk_feedback_tenant_id', 'feedback', type_='foreignkey')
    op.drop_constraint('fk_notifications_tenant_id', 'notifications', type_='foreignkey')
    op.drop_constraint('fk_responses_tenant_id', 'responses', type_='foreignkey')
    op.drop_constraint('fk_leads_tenant_id', 'leads', type_='foreignkey')
    op.drop_constraint('fk_email_messages_tenant_id', 'email_messages', type_='foreignkey')

    # Convert channel back to string
    op.execute("""
        ALTER TABLE responses
        ALTER COLUMN channel TYPE varchar
        USING channel::varchar
    """)
    op.execute("DROP TYPE responsechannel")

    # Drop tenant_id columns
    op.drop_column('feedback', 'tenant_id')
    op.drop_column('notifications', 'tenant_id')
    op.drop_column('responses', 'delivery_error')
    op.drop_column('responses', 'delivery_status')
    op.drop_column('responses', 'telnyx_message_id')
    op.drop_column('responses', 'tenant_id')
    op.drop_column('leads', 'phone_number')
    op.drop_column('leads', 'tenant_id')
    op.drop_column('email_messages', 'tenant_id')

    # Drop tenants table
    op.drop_index(op.f('ix_tenants_api_key_hash'), table_name='tenants')
    op.drop_index(op.f('ix_tenants_slug'), table_name='tenants')
    op.drop_index(op.f('ix_tenants_id'), table_name='tenants')
    op.drop_table('tenants')
