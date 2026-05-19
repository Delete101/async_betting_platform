"""add two-sided betting fields

Revision ID: 0002_add_two_sided_bets
Revises: 0001_initial
Create Date: 2026-05-19 10:15:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '0002_add_two_sided_bets'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            CREATE TYPE bet_selection AS ENUM ('team1_win', 'team2_win');
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END$$;
        """
    )

    op.add_column(
        'events_projection',
        sa.Column('odds_team1', sa.Numeric(10, 2), nullable=False, server_default='1.50'),
    )
    op.add_column(
        'events_projection',
        sa.Column('odds_team2', sa.Numeric(10, 2), nullable=False, server_default='1.50'),
    )
    op.add_column(
        'events_projection',
        sa.Column('team1_name', sa.String(length=120), nullable=False, server_default='Team 1'),
    )
    op.add_column(
        'events_projection',
        sa.Column('team2_name', sa.String(length=120), nullable=False, server_default='Team 2'),
    )

    op.execute('UPDATE events_projection SET odds_team1 = odds, odds_team2 = odds WHERE odds IS NOT NULL')

    op.create_check_constraint(
        'ck_events_projection_odds_team1_gt_one',
        'events_projection',
        'odds_team1 > 1',
    )
    op.create_check_constraint(
        'ck_events_projection_odds_team2_gt_one',
        'events_projection',
        'odds_team2 > 1',
    )

    op.add_column(
        'bets',
        sa.Column(
            'selection',
            postgresql.ENUM('team1_win', 'team2_win', name='bet_selection', create_type=False),
            nullable=False,
            server_default='team1_win',
        ),
    )
    op.create_index('ix_bets_selection', 'bets', ['selection'])


def downgrade() -> None:
    op.drop_index('ix_bets_selection', table_name='bets')
    op.drop_column('bets', 'selection')

    op.drop_constraint('ck_events_projection_odds_team2_gt_one', 'events_projection', type_='check')
    op.drop_constraint('ck_events_projection_odds_team1_gt_one', 'events_projection', type_='check')

    op.drop_column('events_projection', 'team2_name')
    op.drop_column('events_projection', 'team1_name')
    op.drop_column('events_projection', 'odds_team2')
    op.drop_column('events_projection', 'odds_team1')

    op.execute('DROP TYPE IF EXISTS bet_selection')
