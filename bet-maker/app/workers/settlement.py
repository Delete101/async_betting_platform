import asyncio

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.settlement import settle_ready_bets_once


async def run_settlement(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            async with SessionLocal() as session:
                settled = await settle_ready_bets_once(session=session, batch_size=200)
                if settled:
                    await session.commit()
                else:
                    await session.rollback()
        except Exception:
            pass

        await asyncio.sleep(settings.settlement_interval_seconds)
