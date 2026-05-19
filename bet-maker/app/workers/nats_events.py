import asyncio
import json
from contextlib import suppress

from nats.aio.client import Client as NATS

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.projection import upsert_events


async def run_nats_projection_consumer(stop_event: asyncio.Event) -> None:
    nc = NATS()
    try:
        await nc.connect(servers=[settings.nats_url])
        js = nc.jetstream()

        await js.add_stream(
            name=settings.nats_stream,
            subjects=[f'{settings.nats_subject_events_updated.split(".")[0]}.*'],
        )

        sub = await js.pull_subscribe(
            subject=settings.nats_subject_events_updated,
            durable=settings.nats_consumer_name,
        )

        while not stop_event.is_set():
            try:
                msgs = await sub.fetch(50, timeout=1)
            except Exception:
                await asyncio.sleep(0.2)
                continue

            async with SessionLocal() as session:
                upserts: list[dict] = []
                for msg in msgs:
                    payload = json.loads(msg.data.decode('utf-8'))
                    upserts.append(payload)
                    await msg.ack()

                if upserts:
                    await upsert_events(session, upserts)
                    await session.commit()

            await asyncio.sleep(0)
    finally:
        with suppress(Exception):
            await nc.drain()
