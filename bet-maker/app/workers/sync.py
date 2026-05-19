import asyncio
from contextlib import suppress

from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.line_provider_client import LineProviderClient
from app.services.projection import upsert_events


async def run_projection_sync(stop_event: asyncio.Event) -> None:
    client = LineProviderClient()
    await client.connect()
    last_version = 0
    full_sync_counter = 0

    try:
        while not stop_event.is_set():
            try:
                async with SessionLocal() as session:
                    if last_version == 0 or full_sync_counter >= 15:
                        events, newest = await client.get_active_events()
                        await upsert_events(session, events)
                        await session.commit()
                        last_version = max(last_version, newest)
                        full_sync_counter = 0
                    else:
                        events, newest = await client.get_events_changed_since(last_version)
                        await upsert_events(session, events)
                        await session.commit()
                        last_version = max(last_version, newest)
                        full_sync_counter += 1
            except Exception:
                # Keep worker alive; next iteration retries.
                pass

            await asyncio.sleep(settings.sync_interval_seconds)
    finally:
        with suppress(Exception):
            await client.close()
