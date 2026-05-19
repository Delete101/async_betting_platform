import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.grpc_server import serve_grpc
from app.nats_bus import event_bus
from app.schemas import EventCreate, EventOut, EventUpdate
from app.store import store


@asynccontextmanager
async def lifespan(app: FastAPI):
    stop_event = asyncio.Event()
    await event_bus.connect()
    grpc_task = asyncio.create_task(serve_grpc(settings.grpc_host, settings.grpc_port, stop_event))
    app.state.stop_event = stop_event
    app.state.grpc_task = grpc_task

    try:
        yield
    finally:
        stop_event.set()
        await event_bus.close()
        await grpc_task


app = FastAPI(title='line-provider', version='0.1.0', lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.get('/health')
async def health() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/events', response_model=list[EventOut])
async def list_events() -> list[EventOut]:
    return await store.list_events()


@app.post('/events', response_model=EventOut, status_code=201)
async def create_event(payload: EventCreate) -> EventOut:
    try:
        event = await store.create_event(payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    await event_bus.publish_event_updated(event)
    return event


@app.patch('/events/{event_id}', response_model=EventOut)
async def update_event(event_id: str, payload: EventUpdate) -> EventOut:
    try:
        event = await store.update_event(event_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='event not found') from exc

    await event_bus.publish_event_updated(event)
    return event


@app.get('/events/active', response_model=list[EventOut])
async def get_active_events() -> list[EventOut]:
    events, _ = await store.get_active_events(datetime.now(timezone.utc))
    return events
