import asyncio
from datetime import datetime, timezone

import grpc

from app.store import store
from app.schemas import EventOut
from app.generated import line_provider_pb2, line_provider_pb2_grpc


def _to_proto(event: EventOut) -> line_provider_pb2.Event:
    return line_provider_pb2.Event(
        event_id=event.event_id,
        odds=float(event.odds_team1),
        deadline_ts=int(event.deadline_at.timestamp()),
        status=event.status,
        provider_id=event.provider_id,
        commission_mode=event.commission_mode,
        commission_bps=event.commission_bps,
        version=event.version,
        updated_ts=int(event.updated_at.timestamp()),
        odds_team1=float(event.odds_team1),
        odds_team2=float(event.odds_team2),
        team1_name=event.team1_name,
        team2_name=event.team2_name,
    )


class LineProviderGrpcService(line_provider_pb2_grpc.LineProviderServiceServicer):
    async def GetActiveEvents(self, request, context):  # noqa: N802
        now = datetime.fromtimestamp(request.current_ts, tz=timezone.utc)
        events, last_version = await store.get_active_events(now)
        return line_provider_pb2.EventsResponse(
            events=[_to_proto(event) for event in events],
            last_version=last_version,
        )

    async def GetEventsChangedSince(self, request, context):  # noqa: N802
        events, last_version = await store.get_changed_since(request.since_version)
        return line_provider_pb2.EventsResponse(
            events=[_to_proto(event) for event in events],
            last_version=last_version,
        )

    async def GetEventsByIds(self, request, context):  # noqa: N802
        events, last_version = await store.get_by_ids(list(request.event_ids))
        return line_provider_pb2.EventsResponse(
            events=[_to_proto(event) for event in events],
            last_version=last_version,
        )


async def serve_grpc(host: str, port: int, stop_event: asyncio.Event) -> None:
    server = grpc.aio.server(options=[('grpc.so_reuseport', 1)])
    line_provider_pb2_grpc.add_LineProviderServiceServicer_to_server(LineProviderGrpcService(), server)
    server.add_insecure_port(f'{host}:{port}')
    await server.start()
    await stop_event.wait()
    await server.stop(grace=5)
