from decimal import Decimal

from app.models import CommissionMode
from app.services.settlement import _commission, _to_money


def test_commission_none() -> None:
    value = _commission(CommissionMode.none, 0, Decimal('50.00'), Decimal('92.50'))
    assert value == Decimal('0.00')


def test_commission_from_profit() -> None:
    value = _commission(
        CommissionMode.from_profit,
        500,
        Decimal('50.00'),
        Decimal('92.50'),
    )
    # profit = 42.50; 5% => 2.125 (no booking rounding on this step)
    assert value == Decimal('2.125')


def test_commission_from_payout() -> None:
    value = _commission(
        CommissionMode.from_payout,
        500,
        Decimal('50.00'),
        Decimal('92.50'),
    )
    # payout = 92.50; 5% => 4.625 (no booking rounding on this step)
    assert value == Decimal('4.625')


def test_booking_rounds_down_to_money_step() -> None:
    assert _to_money(Decimal('2.129')) == Decimal('2.12')
    assert _to_money(Decimal('4.625')) == Decimal('4.62')
