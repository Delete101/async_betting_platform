import asyncio

from app.workers.nats_events import run_nats_projection_consumer
from app.workers.settlement import run_settlement
from app.workers.sync import run_projection_sync


class WorkerRuntime:
    def __init__(self) -> None:
        self.stop_event = asyncio.Event()
        self.tasks: list[asyncio.Task] = []

    async def start(self) -> None:
        self.tasks = [
            asyncio.create_task(run_projection_sync(self.stop_event), name='projection_sync'),
            asyncio.create_task(run_nats_projection_consumer(self.stop_event), name='nats_projection_consumer'),
            asyncio.create_task(run_settlement(self.stop_event), name='settlement'),
        ]

    async def stop(self) -> None:
        self.stop_event.set()
        for task in self.tasks:
            task.cancel()
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
