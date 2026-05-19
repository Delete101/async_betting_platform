from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LimitProfile


async def ensure_default_limit_profile(session: AsyncSession) -> None:
    exists = await session.scalar(select(LimitProfile).where(LimitProfile.name == 'default'))
    if exists:
        return

    session.add(
        LimitProfile(
            name='default',
            min_stake=Decimal('1.00'),
            max_stake=Decimal('1000.00'),
            max_open_bets=100,
            max_bets_per_day=500,
            daily_turnover_limit=Decimal('10000.00'),
            max_event_exposure=Decimal('2000.00'),
            max_losses_per_day=Decimal('5000.00'),
            cooldown_seconds=0,
        )
    )
