from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import EventProjection


async def upsert_events(session: AsyncSession, events: list[dict]) -> None:
    if not events:
        return

    stmt = insert(EventProjection).values(events)
    stmt = stmt.on_conflict_do_update(
        index_elements=[EventProjection.event_id],
        set_={
            'provider_id': stmt.excluded.provider_id,
            'odds': stmt.excluded.odds,
            'odds_team1': stmt.excluded.odds_team1,
            'odds_team2': stmt.excluded.odds_team2,
            'team1_name': stmt.excluded.team1_name,
            'team2_name': stmt.excluded.team2_name,
            'deadline_at': stmt.excluded.deadline_at,
            'status': stmt.excluded.status,
            'commission_mode': stmt.excluded.commission_mode,
            'commission_bps': stmt.excluded.commission_bps,
            'version': stmt.excluded.version,
            'updated_at': stmt.excluded.updated_at,
        },
        where=(stmt.excluded.version > EventProjection.version),
    )
    await session.execute(stmt)
