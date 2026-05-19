import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import sha256_text
from app.models import (
    Bet,
    BetSelection,
    BetStatus,
    BetStatusHistory,
    EventProjection,
    EventStatus,
    IdempotencyKey,
    LimitProfile,
    User,
    UserLimitBinding,
    Wallet,
)


def _quantize_money(amount: Decimal) -> Decimal:
    return Decimal(amount).quantize(Decimal('0.01'))


async def _get_limit_profile(session: AsyncSession, user_id: UUID) -> LimitProfile:
    profile = await session.scalar(
        select(LimitProfile)
        .join(UserLimitBinding, UserLimitBinding.profile_id == LimitProfile.id)
        .where(UserLimitBinding.user_id == user_id)
    )
    if profile:
        return profile

    profile = await session.scalar(select(LimitProfile).where(LimitProfile.name == 'default'))
    if not profile:
        raise HTTPException(status_code=500, detail='default limit profile not configured')
    return profile


async def place_bet(
    session: AsyncSession,
    user: User,
    event_id: str,
    stake: Decimal,
    selection: BetSelection,
    idempotency_key: str,
) -> tuple[dict[str, Any], bool]:
    now = datetime.now(timezone.utc)
    payload_json = json.dumps({'event_id': event_id, 'stake': str(stake), 'selection': selection.value}, sort_keys=True)
    request_hash = sha256_text(payload_json)

    existing_idempotency = await session.scalar(
        select(IdempotencyKey).where(IdempotencyKey.user_id == user.id, IdempotencyKey.key == idempotency_key)
    )
    if existing_idempotency:
        if existing_idempotency.request_hash != request_hash:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='idempotency key reused with different payload')
        return existing_idempotency.response_json, True

    profile = await _get_limit_profile(session, user.id)

    wallet = await session.scalar(select(Wallet).where(Wallet.user_id == user.id).with_for_update())
    if not wallet:
        raise HTTPException(status_code=400, detail='wallet not found')

    event = await session.scalar(
        select(EventProjection).where(EventProjection.event_id == event_id).with_for_update()
    )
    if not event:
        raise HTTPException(status_code=404, detail='event not found')
    if event.status != EventStatus.pending:
        raise HTTPException(status_code=422, detail='event is not open for bets')
    if event.deadline_at <= now:
        raise HTTPException(status_code=422, detail='bet deadline has passed')

    stake = _quantize_money(stake)

    if stake < profile.min_stake or stake > profile.max_stake:
        raise HTTPException(status_code=422, detail='stake is outside configured limits')

    open_bets = await session.scalar(
        select(func.count(Bet.id)).where(Bet.user_id == user.id, Bet.status == BetStatus.pending)
    )
    if (open_bets or 0) >= profile.max_open_bets:
        raise HTTPException(status_code=422, detail='max open bets reached')

    today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)

    bets_today = await session.scalar(
        select(func.count(Bet.id)).where(Bet.user_id == user.id, Bet.created_at >= today_start)
    )
    if (bets_today or 0) >= profile.max_bets_per_day:
        raise HTTPException(status_code=422, detail='max bets per day reached')

    turnover_today = await session.scalar(
        select(func.coalesce(func.sum(Bet.stake), 0)).where(Bet.user_id == user.id, Bet.created_at >= today_start)
    )
    if _quantize_money(Decimal(turnover_today) + stake) > profile.daily_turnover_limit:
        raise HTTPException(status_code=422, detail='daily turnover limit reached')

    event_exposure = await session.scalar(
        select(func.coalesce(func.sum(Bet.stake), 0)).where(
            Bet.user_id == user.id,
            Bet.event_id == event_id,
            Bet.status == BetStatus.pending,
        )
    )
    if _quantize_money(Decimal(event_exposure) + stake) > profile.max_event_exposure:
        raise HTTPException(status_code=422, detail='max event exposure reached')

    losses_today = await session.scalar(
        select(func.coalesce(func.sum(Bet.stake), 0)).where(
            Bet.user_id == user.id,
            Bet.status == BetStatus.lost,
            Bet.settled_at >= today_start,
        )
    )
    if _quantize_money(Decimal(losses_today) + stake) > profile.max_losses_per_day:
        raise HTTPException(status_code=422, detail='max losses per day reached')

    if wallet.balance < stake:
        raise HTTPException(status_code=422, detail='insufficient balance')

    wallet.balance = _quantize_money(Decimal(wallet.balance) - stake)

    bet = Bet(
        user_id=user.id,
        event_id=event.event_id,
        stake=stake,
        odds_snapshot=event.odds_team1 if selection == BetSelection.team1_win else event.odds_team2,
        selection=selection,
        commission_mode_snapshot=event.commission_mode,
        commission_bps_snapshot=event.commission_bps,
        status=BetStatus.pending,
    )
    session.add(bet)
    await session.flush()

    session.add(BetStatusHistory(bet_id=bet.id, from_status=None, to_status=BetStatus.pending.value, reason='bet accepted'))

    response = {'bet_id': str(bet.id), 'status': bet.status.value, 'selection': selection.value}
    expires_at = now + timedelta(seconds=settings.idempotency_ttl_seconds)
    session.add(
        IdempotencyKey(
            user_id=user.id,
            key=idempotency_key,
            request_hash=request_hash,
            response_json=response,
            expires_at=expires_at,
        )
    )

    return response, False


async def list_user_bets(session: AsyncSession, user_id: UUID) -> list[Bet]:
    rows = await session.scalars(select(Bet).where(Bet.user_id == user_id).order_by(Bet.created_at.desc()))
    return list(rows)
