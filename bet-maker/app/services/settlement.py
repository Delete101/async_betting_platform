from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Bet, BetStatus, BetStatusHistory, CommissionMode, EventProjection, EventStatus, Wallet


MONEY_STEP = Decimal('0.01')


def _to_money(amount: Decimal) -> Decimal:
    # Betting/finance safe approach: truncate to currency minor unit only at booking boundary.
    return Decimal(amount).quantize(MONEY_STEP, rounding=ROUND_DOWN)


def _commission(mode: CommissionMode, bps: int, stake: Decimal, gross: Decimal) -> Decimal:
    if mode == CommissionMode.none or bps == 0:
        return Decimal('0.00')

    ratio = Decimal(bps) / Decimal(10_000)
    if mode == CommissionMode.from_payout:
        return gross * ratio

    profit = gross - stake
    return max(Decimal('0.00'), profit) * ratio


async def settle_ready_bets_once(session: AsyncSession, batch_size: int = 200) -> int:
    rows = await session.execute(
        select(Bet, EventProjection)
        .join(EventProjection, EventProjection.event_id == Bet.event_id)
        .where(
            Bet.status == BetStatus.pending,
            EventProjection.status.in_([EventStatus.team1_win, EventStatus.team2_win]),
        )
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    )

    settled = 0
    now = datetime.now(timezone.utc)

    for bet, event in rows.all():
        if event.status.value == bet.selection.value:
            new_status = BetStatus.won
            gross_raw = Decimal(bet.stake) * Decimal(bet.odds_snapshot)
            commission_raw = _commission(
                mode=CommissionMode(bet.commission_mode_snapshot),
                bps=int(bet.commission_bps_snapshot),
                stake=Decimal(bet.stake),
                gross=gross_raw,
            )
            gross = _to_money(gross_raw)
            payout = _to_money(gross_raw - commission_raw)
            commission = gross - payout

            wallet = await session.scalar(select(Wallet).where(Wallet.user_id == bet.user_id).with_for_update())
            if wallet:
                wallet.balance = _to_money(Decimal(wallet.balance) + payout)
        else:
            new_status = BetStatus.lost
            gross = Decimal('0.00')
            commission = Decimal('0.00')
            payout = Decimal('0.00')

        old_status = bet.status
        bet.status = new_status
        bet.payout_gross = gross
        bet.commission_amount = commission
        bet.payout_net = payout
        bet.settled_at = now
        session.add(
            BetStatusHistory(
                bet_id=bet.id,
                from_status=old_status.value,
                to_status=new_status.value,
                reason='event completed',
            )
        )
        settled += 1

    return settled
