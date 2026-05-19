from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models import BetSelection, BetStatus


class BetCreateRequest(BaseModel):
    event_id: str = Field(min_length=1, max_length=100)
    stake: Decimal = Field(gt=0)
    selection: BetSelection = BetSelection.team1_win


class BetCreateResponse(BaseModel):
    bet_id: UUID
    status: BetStatus
    selection: BetSelection


class BetOut(BaseModel):
    bet_id: UUID
    event_id: str
    stake: Decimal
    selection: BetSelection
    status: BetStatus
    payout_net: Decimal
    created_at: datetime
