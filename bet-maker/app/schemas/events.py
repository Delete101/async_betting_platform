from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models import CommissionMode, EventStatus


class EventOut(BaseModel):
    event_id: str
    odds: Decimal
    odds_team1: Decimal
    odds_team2: Decimal
    team1_name: str
    team2_name: str
    deadline_at: datetime
    status: EventStatus
    provider_id: str
    commission_mode: CommissionMode
    commission_bps: int
    version: int
