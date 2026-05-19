from app.models import BetSelection
from app.schemas.bets import BetCreateRequest


def test_bet_request_selection_default() -> None:
    req = BetCreateRequest(event_id='match-1', stake='25.00')
    assert req.selection == BetSelection.team1_win


def test_bet_request_selection_team2() -> None:
    req = BetCreateRequest(event_id='match-1', stake='25.00', selection='team2_win')
    assert req.selection == BetSelection.team2_win
