from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class EventStatus(str, Enum):
    pending = 'pending'
    team1_win = 'team1_win'
    team2_win = 'team2_win'


class CommissionMode(str, Enum):
    none = 'none'
    from_profit = 'from_profit'
    from_payout = 'from_payout'


class EventCreate(BaseModel):
    event_id: str = Field(min_length=1, max_length=100)
    odds: Decimal | None = Field(default=None, gt=1)
    odds_team1: Decimal | None = Field(default=None, gt=1)
    odds_team2: Decimal | None = Field(default=None, gt=1)
    deadline_at: datetime
    provider_id: str = Field(default='default', min_length=1, max_length=100)
    commission_mode: CommissionMode = CommissionMode.none
    commission_bps: int = Field(default=0, ge=0, le=10_000)
    team1_name: str = Field(default='Team 1', min_length=1, max_length=120)
    team2_name: str = Field(default='Team 2', min_length=1, max_length=120)

    @model_validator(mode='after')
    def fill_odds(self) -> 'EventCreate':
        team1 = self.odds_team1 if self.odds_team1 is not None else self.odds
        if team1 is None:
            raise ValueError('odds_team1 (or odds) is required')

        team2 = self.odds_team2 if self.odds_team2 is not None else team1
        self.odds_team1 = team1
        self.odds_team2 = team2
        return self


class EventUpdate(BaseModel):
    odds: Decimal | None = Field(default=None, gt=1)
    odds_team1: Decimal | None = Field(default=None, gt=1)
    odds_team2: Decimal | None = Field(default=None, gt=1)
    deadline_at: datetime | None = None
    status: EventStatus | None = None
    commission_mode: CommissionMode | None = None
    commission_bps: int | None = Field(default=None, ge=0, le=10_000)
    team1_name: str | None = Field(default=None, min_length=1, max_length=120)
    team2_name: str | None = Field(default=None, min_length=1, max_length=120)


class EventOut(BaseModel):
    event_id: str
    odds: Decimal
    odds_team1: Decimal
    odds_team2: Decimal
    deadline_at: datetime
    status: EventStatus
    provider_id: str
    commission_mode: CommissionMode
    commission_bps: int
    team1_name: str
    team2_name: str
    version: int
    updated_at: datetime
