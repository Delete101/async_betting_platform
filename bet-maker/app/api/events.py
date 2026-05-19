from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.models import EventProjection, EventStatus
from app.schemas.events import EventOut

router = APIRouter(prefix='/events', tags=['events'])


@router.get('', response_model=list[EventOut])
async def list_events(session: AsyncSession = Depends(get_session)) -> list[EventOut]:
    now = datetime.now(timezone.utc)
    rows = await session.scalars(
        select(EventProjection)
        .where(EventProjection.status == EventStatus.pending, EventProjection.deadline_at > now)
        .order_by(EventProjection.deadline_at.asc())
    )
    return list(rows)
