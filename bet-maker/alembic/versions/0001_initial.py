"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-18 18:00:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


user_status = postgresql.ENUM('active', 'blocked', 'self_excluded', name='user_status', create_type=False)
event_status = postgresql.ENUM('pending', 'team1_win', 'team2_win', name='event_status', create_type=False)
commission_mode = postgresql.ENUM('none', 'from_profit', 'from_payout', name='commission_mode', create_type=False)
commission_mode_snapshot = postgresql.ENUM(
    'none',
    'from_profit',
    'from_payout',
    name='commission_mode_snapshot',
    create_type=False,
)
bet_status = postgresql.ENUM('pending', 'won', 'lost', 'rejected', 'manual_review', name='bet_status', create_type=False)


def _create_enum_if_missing(enum_name: str, values: list[str]) -> None:
    values_sql = ', '.join(f"'{value}'" for value in values)
    op.execute(
        f"""
        DO $$
        BEGIN
            CREATE TYPE {enum_name} AS ENUM ({values_sql});
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END$$;
        """
    )


def upgrade() -> None:
    _create_enum_if_missing('user_status', ['active', 'blocked', 'self_excluded'])
    _create_enum_if_missing('event_status', ['pending', 'team1_win', 'team2_win'])
    _create_enum_if_missing('commission_mode', ['none', 'from_profit', 'from_payout'])
    _create_enum_if_missing('commission_mode_snapshot', ['none', 'from_profit', 'from_payout'])
    _create_enum_if_missing('bet_status', ['pending', 'won', 'lost', 'rejected', 'manual_review'])

    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=500), nullable=False),
        sa.Column('status', user_status, nullable=False, server_default='active'),
        sa.Column('risk_level', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('email', name='uq_users_email'),
    )
    op.create_index('ix_users_email', 'users', ['email'])

    op.create_table(
        'limit_profiles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('min_stake', sa.Numeric(14, 2), nullable=False),
        sa.Column('max_stake', sa.Numeric(14, 2), nullable=False),
        sa.Column('max_open_bets', sa.Integer(), nullable=False),
        sa.Column('max_bets_per_day', sa.Integer(), nullable=False),
        sa.Column('daily_turnover_limit', sa.Numeric(14, 2), nullable=False),
        sa.Column('max_event_exposure', sa.Numeric(14, 2), nullable=False),
        sa.Column('max_losses_per_day', sa.Numeric(14, 2), nullable=False),
        sa.Column('cooldown_seconds', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('name', name='uq_limit_profiles_name'),
    )

    op.create_table(
        'user_limit_binding',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('profile_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('limit_profiles.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('overrides', sa.JSON(), nullable=True),
    )

    op.create_table(
        'wallets',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('currency', sa.String(length=8), nullable=False, server_default='USD'),
        sa.Column('balance', sa.Numeric(16, 2), nullable=False, server_default='10000.00'),
    )

    op.create_table(
        'refresh_sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('refresh_token_hash', sa.String(length=64), nullable=False),
        sa.Column('jti', sa.String(length=64), nullable=False),
        sa.Column('fingerprint', sa.String(length=255), nullable=True),
        sa.Column('ip', sa.String(length=64), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_refresh_sessions_user_id', 'refresh_sessions', ['user_id'])
    op.create_index('ix_refresh_sessions_hash', 'refresh_sessions', ['refresh_token_hash'])

    op.create_table(
        'events_projection',
        sa.Column('event_id', sa.String(length=100), primary_key=True, nullable=False),
        sa.Column('provider_id', sa.String(length=100), nullable=False),
        sa.Column('odds', sa.Numeric(10, 2), nullable=False),
        sa.Column('deadline_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', event_status, nullable=False),
        sa.Column('commission_mode', commission_mode, nullable=False),
        sa.Column('commission_bps', sa.Integer(), nullable=False),
        sa.Column('version', sa.BigInteger(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint('odds > 1', name='ck_events_projection_odds_gt_one'),
        sa.CheckConstraint('commission_bps >= 0 AND commission_bps <= 10000', name='ck_events_projection_commission_bps'),
    )
    op.create_index('ix_events_projection_deadline_at', 'events_projection', ['deadline_at'])
    op.create_index('ix_events_projection_status', 'events_projection', ['status'])
    op.create_index('ix_events_projection_version', 'events_projection', ['version'])

    op.create_table(
        'bets',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('event_id', sa.String(length=100), sa.ForeignKey('events_projection.event_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('stake', sa.Numeric(14, 2), nullable=False),
        sa.Column('odds_snapshot', sa.Numeric(10, 2), nullable=False),
        sa.Column('commission_mode_snapshot', commission_mode_snapshot, nullable=False),
        sa.Column('commission_bps_snapshot', sa.Integer(), nullable=False),
        sa.Column('status', bet_status, nullable=False),
        sa.Column('payout_gross', sa.Numeric(16, 2), nullable=False, server_default='0.00'),
        sa.Column('commission_amount', sa.Numeric(16, 2), nullable=False, server_default='0.00'),
        sa.Column('payout_net', sa.Numeric(16, 2), nullable=False, server_default='0.00'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('settled_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint('stake > 0', name='ck_bets_stake_positive'),
    )
    op.create_index('ix_bets_user_id', 'bets', ['user_id'])
    op.create_index('ix_bets_event_id', 'bets', ['event_id'])
    op.create_index('ix_bets_status', 'bets', ['status'])
    op.create_index('ix_bets_created_at', 'bets', ['created_at'])

    op.create_table(
        'bet_status_history',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('bet_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('bets.id', ondelete='CASCADE'), nullable=False),
        sa.Column('from_status', sa.String(length=32), nullable=True),
        sa.Column('to_status', sa.String(length=32), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_bet_status_history_bet_id', 'bet_status_history', ['bet_id'])

    op.create_table(
        'idempotency_keys',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('key', sa.String(length=128), nullable=False),
        sa.Column('request_hash', sa.String(length=64), nullable=False),
        sa.Column('response_json', sa.JSON(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('user_id', 'key', name='uq_idempotency_user_key'),
    )
    op.create_index('ix_idempotency_user_id', 'idempotency_keys', ['user_id'])
    op.create_index('ix_idempotency_expires_at', 'idempotency_keys', ['expires_at'])

    op.create_table(
        'processed_messages',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('message_id', sa.String(length=255), nullable=False),
        sa.Column('processed_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('message_id', name='uq_processed_messages_message_id'),
    )
    op.create_index('ix_processed_messages_message_id', 'processed_messages', ['message_id'])


def downgrade() -> None:
    op.drop_index('ix_processed_messages_message_id', table_name='processed_messages')
    op.drop_table('processed_messages')

    op.drop_index('ix_idempotency_expires_at', table_name='idempotency_keys')
    op.drop_index('ix_idempotency_user_id', table_name='idempotency_keys')
    op.drop_table('idempotency_keys')

    op.drop_index('ix_bet_status_history_bet_id', table_name='bet_status_history')
    op.drop_table('bet_status_history')

    op.drop_index('ix_bets_created_at', table_name='bets')
    op.drop_index('ix_bets_status', table_name='bets')
    op.drop_index('ix_bets_event_id', table_name='bets')
    op.drop_index('ix_bets_user_id', table_name='bets')
    op.drop_table('bets')

    op.drop_index('ix_events_projection_version', table_name='events_projection')
    op.drop_index('ix_events_projection_status', table_name='events_projection')
    op.drop_index('ix_events_projection_deadline_at', table_name='events_projection')
    op.drop_table('events_projection')

    op.drop_index('ix_refresh_sessions_hash', table_name='refresh_sessions')
    op.drop_index('ix_refresh_sessions_user_id', table_name='refresh_sessions')
    op.drop_table('refresh_sessions')

    op.drop_table('wallets')
    op.drop_table('user_limit_binding')
    op.drop_table('limit_profiles')

    op.drop_index('ix_users_email', table_name='users')
    op.drop_table('users')

    op.execute('DROP TYPE IF EXISTS bet_status')
    op.execute('DROP TYPE IF EXISTS commission_mode_snapshot')
    op.execute('DROP TYPE IF EXISTS commission_mode')
    op.execute('DROP TYPE IF EXISTS event_status')
    op.execute('DROP TYPE IF EXISTS user_status')
