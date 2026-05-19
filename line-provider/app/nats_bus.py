import json
from contextlib import suppress

from nats.aio.client import Client as NATS
from nats.js import JetStreamContext

from app.config import settings
from app.schemas import EventOut


class EventBus:
    def __init__(self) -> None:
        self._nc: NATS | None = None
        self._js: JetStreamContext | None = None

    async def connect(self) -> None:
        self._nc = NATS()
        await self._nc.connect(servers=[settings.nats_url])
        self._js = self._nc.jetstream()

        # Ensure stream exists for durability.
        await self._js.add_stream(
            name=settings.nats_stream,
            subjects=[f'{settings.nats_subject_events_updated.split(".")[0]}.*'],
        )

    async def close(self) -> None:
        if self._nc:
            with suppress(Exception):
                await self._nc.drain()

    async def publish_event_updated(self, event: EventOut) -> None:
        if not self._js:
            return
        payload = event.model_dump(mode='json')
        await self._js.publish(
            subject=settings.nats_subject_events_updated,
            payload=json.dumps(payload).encode('utf-8'),
            headers={'Nats-Msg-Id': f'event:{event.event_id}:v{event.version}'},
        )


event_bus = EventBus()
