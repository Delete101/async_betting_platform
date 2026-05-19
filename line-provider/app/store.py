import asyncio
from datetime import datetime, timezone
from decimal import Decimal

from app.schemas import CommissionMode, EventCreate, EventOut, EventStatus, EventUpdate


class EventStore:
    def __init__(self) -> None:
        self._events: dict[str, EventOut] = {}
        self._version: int = 0
        self._lock = asyncio.Lock()

    async def list_events(self) -> list[EventOut]:
        async with self._lock:
            return sorted(self._events.values(), key=lambda e: e.event_id)

    async def get_active_events(self, now: datetime) -> tuple[list[EventOut], int]:
        async with self._lock:
            events = [
                event
                for event in self._events.values()
                if event.status == EventStatus.pending and event.deadline_at > now
            ]
            return sorted(events, key=lambda e: e.deadline_at), self._version

    async def get_by_ids(self, event_ids: list[str]) -> tuple[list[EventOut], int]:
        async with self._lock:
            events = [self._events[eid] for eid in event_ids if eid in self._events]
            return events, self._version

    async def get_changed_since(self, version: int) -> tuple[list[EventOut], int]:
        async with self._lock:
            events = [event for event in self._events.values() if event.version > version]
            return sorted(events, key=lambda e: e.version), self._version

    async def create_event(self, payload: EventCreate) -> EventOut:
        async with self._lock:
            if payload.event_id in self._events:
                raise ValueError(f'event {payload.event_id} already exists')

            self._version += 1
            now = datetime.now(timezone.utc)
            event = EventOut(
                event_id=payload.event_id,
                odds=Decimal(payload.odds_team1).quantize(Decimal('0.01')),
                odds_team1=Decimal(payload.odds_team1).quantize(Decimal('0.01')),
                odds_team2=Decimal(payload.odds_team2).quantize(Decimal('0.01')),
                deadline_at=payload.deadline_at,
                status=EventStatus.pending,
                provider_id=payload.provider_id,
                commission_mode=payload.commission_mode,
                commission_bps=payload.commission_bps,
                team1_name=payload.team1_name,
                team2_name=payload.team2_name,
                version=self._version,
                updated_at=now,
            )
            self._events[payload.event_id] = event
            return event

    async def update_event(self, event_id: str, payload: EventUpdate) -> EventOut:
        async with self._lock:
            event = self._events.get(event_id)
            if not event:
                raise KeyError(event_id)

            next_team1 = payload.odds_team1
            if next_team1 is None and payload.odds is not None:
                next_team1 = payload.odds

            odds_team1 = event.odds_team1 if next_team1 is None else Decimal(next_team1).quantize(Decimal('0.01'))
            odds_team2 = (
                event.odds_team2
                if payload.odds_team2 is None
                else Decimal(payload.odds_team2).quantize(Decimal('0.01'))
            )
            deadline_at = event.deadline_at if payload.deadline_at is None else payload.deadline_at
            status = event.status if payload.status is None else payload.status
            commission_mode = event.commission_mode if payload.commission_mode is None else payload.commission_mode
            commission_bps = event.commission_bps if payload.commission_bps is None else payload.commission_bps
            team1_name = event.team1_name if payload.team1_name is None else payload.team1_name
            team2_name = event.team2_name if payload.team2_name is None else payload.team2_name

            self._version += 1
            updated = EventOut(
                event_id=event.event_id,
                odds=odds_team1,
                odds_team1=odds_team1,
                odds_team2=odds_team2,
                deadline_at=deadline_at,
                status=status,
                provider_id=event.provider_id,
                commission_mode=commission_mode,
                commission_bps=commission_bps,
                team1_name=team1_name,
                team2_name=team2_name,
                version=self._version,
                updated_at=datetime.now(timezone.utc),
            )
            self._events[event_id] = updated
            return updated


store = EventStore()
