"""Initial migration - create all tables

Revision ID: 001
Revises:
Create Date: 2025-01-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Organizations
    op.create_table(
        'organizations',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('tier', sa.String(50), nullable=False, default='free'),
        sa.Column('max_miners', sa.Integer(), nullable=False, default=100),
        sa.Column('max_sites', sa.Integer(), nullable=False, default=5),
        sa.Column('max_users', sa.Integer(), nullable=False, default=5),
        sa.Column('stripe_customer_id', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug'),
    )

    # Users
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('roles', postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('totp_secret', sa.String(255), nullable=True),
        sa.Column('is_2fa_enabled', sa.Boolean(), nullable=False, default=False),
        sa.Column('notify_email', sa.Boolean(), nullable=False, default=True),
        sa.Column('notify_discord', sa.String(255), nullable=True),
        sa.Column('notify_telegram', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
        sa.UniqueConstraint('email'),
    )
    op.create_index('ix_users_email', 'users', ['email'])
    op.create_index('ix_users_org_id', 'users', ['org_id'])

    # Sites
    op.create_table(
        'sites',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('address', sa.String(500), nullable=True),
        sa.Column('city', sa.String(100), nullable=True),
        sa.Column('state', sa.String(100), nullable=True),
        sa.Column('country', sa.String(100), nullable=True),
        sa.Column('latitude', sa.Float(), nullable=True),
        sa.Column('longitude', sa.Float(), nullable=True),
        sa.Column('timezone', sa.String(50), nullable=False, default='UTC'),
        sa.Column('electricity_cost_kwh', sa.Float(), nullable=True),
        sa.Column('power_capacity_kw', sa.Float(), nullable=True),
        sa.Column('subnet', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
    )
    op.create_index('ix_sites_org_id', 'sites', ['org_id'])

    # Agents
    op.create_table(
        'agents',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('site_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('api_key', sa.String(100), nullable=False),
        sa.Column('api_key_hash', sa.String(255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_online', sa.Boolean(), nullable=False, default=False),
        sa.Column('last_heartbeat', sa.DateTime(timezone=True), nullable=True),
        sa.Column('version', sa.String(50), nullable=True),
        sa.Column('hostname', sa.String(255), nullable=True),
        sa.Column('ip_address', sa.String(50), nullable=True),
        sa.Column('os_info', sa.String(255), nullable=True),
        sa.Column('poll_interval_seconds', sa.Integer(), nullable=False, default=60),
        sa.Column('scan_subnets', sa.String(500), nullable=True),
        sa.Column('miner_count', sa.Integer(), nullable=False, default=0),
        sa.Column('last_scan_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['site_id'], ['sites.id']),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
        sa.UniqueConstraint('api_key'),
    )
    op.create_index('ix_agents_api_key', 'agents', ['api_key'])
    op.create_index('ix_agents_site_id', 'agents', ['site_id'])
    op.create_index('ix_agents_org_id', 'agents', ['org_id'])

    # Miner Groups
    op.create_table(
        'miner_groups',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('color', sa.String(20), nullable=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
    )
    op.create_index('ix_miner_groups_org_id', 'miner_groups', ['org_id'])

    # Miners
    op.create_table(
        'miners',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('ip_address', sa.String(50), nullable=False),
        sa.Column('mac_address', sa.String(20), nullable=True),
        sa.Column('hostname', sa.String(255), nullable=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('site_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('agent_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('manufacturer', sa.String(50), nullable=False, default='other'),
        sa.Column('model', sa.String(100), nullable=True),
        sa.Column('serial_number', sa.String(100), nullable=True),
        sa.Column('firmware_version', sa.String(100), nullable=True),
        sa.Column('firmware_type', sa.String(50), nullable=True),
        sa.Column('api_type', sa.String(50), nullable=False, default='cgminer'),
        sa.Column('api_port', sa.Integer(), nullable=False, default=4028),
        sa.Column('web_username', sa.String(100), nullable=True),
        sa.Column('web_password', sa.String(255), nullable=True),
        sa.Column('api_password', sa.String(255), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, default='unknown'),
        sa.Column('last_seen', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_poll_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('hashrate_th', sa.Float(), nullable=True),
        sa.Column('hashrate_avg_th', sa.Float(), nullable=True),
        sa.Column('temperature_avg', sa.Float(), nullable=True),
        sa.Column('temperature_max', sa.Float(), nullable=True),
        sa.Column('fan_speed_avg', sa.Integer(), nullable=True),
        sa.Column('fan_speed_max', sa.Integer(), nullable=True),
        sa.Column('power_watts', sa.Float(), nullable=True),
        sa.Column('efficiency', sa.Float(), nullable=True),
        sa.Column('uptime_seconds', sa.Integer(), nullable=True),
        sa.Column('current_pool_url', sa.String(500), nullable=True),
        sa.Column('current_pool_user', sa.String(255), nullable=True),
        sa.Column('board_info', postgresql.JSONB(), nullable=True),
        sa.Column('pool_info', postgresql.JSONB(), nullable=True),
        sa.Column('network_info', postgresql.JSONB(), nullable=True),
        sa.Column('name', sa.String(255), nullable=True),
        sa.Column('location', sa.String(255), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('tags', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['site_id'], ['sites.id']),
        sa.ForeignKeyConstraint(['agent_id'], ['agents.id']),
    )
    op.create_index('ix_miners_ip_address', 'miners', ['ip_address'])
    op.create_index('ix_miners_mac_address', 'miners', ['mac_address'])
    op.create_index('ix_miners_org_id', 'miners', ['org_id'])
    op.create_index('ix_miners_site_id', 'miners', ['site_id'])
    op.create_index('ix_miners_agent_id', 'miners', ['agent_id'])
    op.create_index('ix_miners_status', 'miners', ['status'])

    # Miner Group Assignments
    op.create_table(
        'miner_group_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('miner_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('group_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['miner_id'], ['miners.id']),
        sa.ForeignKeyConstraint(['group_id'], ['miner_groups.id']),
    )
    op.create_index('ix_miner_group_assignments_miner_id', 'miner_group_assignments', ['miner_id'])
    op.create_index('ix_miner_group_assignments_group_id', 'miner_group_assignments', ['group_id'])

    # Pools
    op.create_table(
        'pools',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('miner_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False, default=0),
        sa.Column('url', sa.String(500), nullable=False),
        sa.Column('user', sa.String(255), nullable=False),
        sa.Column('password', sa.String(255), nullable=False, default='x'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['miner_id'], ['miners.id']),
    )
    op.create_index('ix_pools_miner_id', 'pools', ['miner_id'])

    # Pool Templates
    op.create_table(
        'pool_templates',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('pool1_url', sa.String(500), nullable=False),
        sa.Column('pool1_user', sa.String(255), nullable=False),
        sa.Column('pool1_password', sa.String(255), nullable=False, default='x'),
        sa.Column('pool2_url', sa.String(500), nullable=True),
        sa.Column('pool2_user', sa.String(255), nullable=True),
        sa.Column('pool2_password', sa.String(255), nullable=True),
        sa.Column('pool3_url', sa.String(500), nullable=True),
        sa.Column('pool3_user', sa.String(255), nullable=True),
        sa.Column('pool3_password', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
    )
    op.create_index('ix_pool_templates_org_id', 'pool_templates', ['org_id'])

    # Alert Rules
    op.create_table(
        'alert_rules',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, default=True),
        sa.Column('condition', sa.String(50), nullable=False),
        sa.Column('severity', sa.String(50), nullable=False, default='warning'),
        sa.Column('threshold_value', sa.Float(), nullable=True),
        sa.Column('threshold_percent', sa.Float(), nullable=True),
        sa.Column('duration_seconds', sa.Integer(), nullable=False, default=300),
        sa.Column('site_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('group_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('miner_ids', postgresql.ARRAY(postgresql.UUID(as_uuid=False)), nullable=True),
        sa.Column('notify_email', sa.Boolean(), nullable=False, default=True),
        sa.Column('notify_discord', sa.Boolean(), nullable=False, default=False),
        sa.Column('notify_telegram', sa.Boolean(), nullable=False, default=False),
        sa.Column('notify_webhook', sa.String(500), nullable=True),
        sa.Column('cooldown_minutes', sa.Integer(), nullable=False, default=30),
        sa.Column('last_triggered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['site_id'], ['sites.id']),
        sa.ForeignKeyConstraint(['group_id'], ['miner_groups.id']),
    )
    op.create_index('ix_alert_rules_org_id', 'alert_rules', ['org_id'])

    # Alerts
    op.create_table(
        'alerts',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('rule_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('miner_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('site_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('condition', sa.String(50), nullable=False),
        sa.Column('severity', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, default='active'),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('details', postgresql.JSONB(), nullable=True),
        sa.Column('triggered_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('acknowledged_by', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notifications_sent', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['rule_id'], ['alert_rules.id']),
        sa.ForeignKeyConstraint(['miner_id'], ['miners.id']),
        sa.ForeignKeyConstraint(['site_id'], ['sites.id']),
        sa.ForeignKeyConstraint(['acknowledged_by'], ['users.id']),
    )
    op.create_index('ix_alerts_org_id', 'alerts', ['org_id'])
    op.create_index('ix_alerts_miner_id', 'alerts', ['miner_id'])
    op.create_index('ix_alerts_status', 'alerts', ['status'])

    # Commands
    op.create_table(
        'commands',
        sa.Column('id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('agent_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('miner_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('command_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, default='pending'),
        sa.Column('params', postgresql.JSONB(), nullable=True),
        sa.Column('target_miner_ids', postgresql.JSONB(), nullable=True),
        sa.Column('target_group_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('target_site_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('queued_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('result', postgresql.JSONB(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('batch_id', postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column('batch_total', sa.Integer(), nullable=True),
        sa.Column('batch_completed', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['agent_id'], ['agents.id']),
        sa.ForeignKeyConstraint(['miner_id'], ['miners.id']),
        sa.ForeignKeyConstraint(['target_group_id'], ['miner_groups.id']),
        sa.ForeignKeyConstraint(['target_site_id'], ['sites.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
    )
    op.create_index('ix_commands_org_id', 'commands', ['org_id'])
    op.create_index('ix_commands_agent_id', 'commands', ['agent_id'])
    op.create_index('ix_commands_miner_id', 'commands', ['miner_id'])
    op.create_index('ix_commands_status', 'commands', ['status'])
    op.create_index('ix_commands_batch_id', 'commands', ['batch_id'])


def downgrade() -> None:
    op.drop_table('commands')
    op.drop_table('alerts')
    op.drop_table('alert_rules')
    op.drop_table('pool_templates')
    op.drop_table('pools')
    op.drop_table('miner_group_assignments')
    op.drop_table('miners')
    op.drop_table('miner_groups')
    op.drop_table('agents')
    op.drop_table('sites')
    op.drop_table('users')
    op.drop_table('organizations')
