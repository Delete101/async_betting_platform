from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_session
from app.models import User
from app.schemas.bets import BetCreateRequest, BetCreateResponse, BetOut
from app.services.bets import list_user_bets, place_bet
from app.services.rate_limit import check_rate_limit

router = APIRouter(prefix='/bets', tags=['bets'])


@router.post('', response_model=BetCreateResponse, status_code=201)
async def create_bet(
    payload: BetCreateRequest,
    idempotency_key: str | None = Header(default=None, alias='Idempotency-Key'),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> BetCreateResponse:
    if not idempotency_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Idempotency-Key header is required')

    await check_rate_limit(f'bet:{current_user.id}')

    response, from_cache = await place_bet(
        session=session,
        user=current_user,
        event_id=payload.event_id,
        stake=payload.stake,
        selection=payload.selection,
        idempotency_key=idempotency_key,
    )
    if not from_cache:
        await session.commit()

    response_selection = response.get('selection', payload.selection.value)
    return BetCreateResponse(
        bet_id=response['bet_id'],
        status=response['status'],
        selection=response_selection,
    )


@router.get('', response_model=list[BetOut])
async def get_bets(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[BetOut]:
    rows = await list_user_bets(session=session, user_id=current_user.id)
    return [
        BetOut(
            bet_id=row.id,
            event_id=row.event_id,
            stake=row.stake,
            selection=row.selection,
            status=row.status,
            payout_net=row.payout_net,
            created_at=row.created_at,
        )
        for row in rows
    ]
