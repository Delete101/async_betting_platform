from datetime import datetime, timezone

import grpc

from app.core.config import settings
from app.generated import line_provider_pb2, line_provider_pb2_grpc


class LineProviderClient:
    def __init__(self) -> None:
        self._channel: grpc.aio.Channel | None = None
        self._stub: line_provider_pb2_grpc.LineProviderServiceStub | None = None

    async def connect(self) -> None:
        self._channel = grpc.aio.insecure_channel(settings.line_provider_grpc_target)
        self._stub = line_provider_pb2_grpc.LineProviderServiceStub(self._channel)

    async def close(self) -> None:
        if self._channel:
            await self._channel.close()

    async def get_active_events(self) -> tuple[list[dict], int]:
        assert self._stub is not None
        resp = await self._stub.GetActiveEvents(
            line_provider_pb2.ActiveEventsRequest(current_ts=int(datetime.now(timezone.utc).timestamp()))
        )
        return [self._to_event_dict(event) for event in resp.events], resp.last_version

    async def get_events_changed_since(self, since_version: int) -> tuple[list[dict], int]:
        assert self._stub is not None
        resp = await self._stub.GetEventsChangedSince(
            line_provider_pb2.ChangedSinceRequest(since_version=since_version)
        )
        return [self._to_event_dict(event) for event in resp.events], resp.last_version

    async def get_events_by_ids(self, event_ids: list[str]) -> tuple[list[dict], int]:
        assert self._stub is not None
        if not event_ids:
            return [], 0
        resp = await self._stub.GetEventsByIds(line_provider_pb2.EventsByIdsRequest(event_ids=event_ids))
        return [self._to_event_dict(event) for event in resp.events], resp.last_version

    @staticmethod
    def _to_event_dict(event) -> dict:
        return {
            'event_id': event.event_id,
            'odds': round(float(event.odds), 2),
            'odds_team1': round(float(event.odds_team1 or event.odds), 2),
            'odds_team2': round(float(event.odds_team2 or event.odds), 2),
            'deadline_at': datetime.fromtimestamp(event.deadline_ts, tz=timezone.utc),
            'status': event.status,
            'provider_id': event.provider_id,
            'commission_mode': event.commission_mode,
            'commission_bps': int(event.commission_bps),
            'team1_name': event.team1_name or 'Team 1',
            'team2_name': event.team2_name or 'Team 2',
            'version': int(event.version),
            'updated_at': datetime.fromtimestamp(event.updated_ts, tz=timezone.utc),
        }
