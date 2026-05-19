import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum as PyEnum

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserStatus(str, PyEnum):
    active = 'active'
    blocked = 'blocked'
    self_excluded = 'self_excluded'


class EventStatus(str, PyEnum):
    pending = 'pending'
    team1_win = 'team1_win'
    team2_win = 'team2_win'


class CommissionMode(str, PyEnum):
    none = 'none'
    from_profit = 'from_profit'
    from_payout = 'from_payout'


class BetStatus(str, PyEnum):
    pending = 'pending'
    won = 'won'
    lost = 'lost'
    rejected = 'rejected'
    manual_review = 'manual_review'


class BetSelection(str, PyEnum):
    team1_win = 'team1_win'
    team2_win = 'team2_win'


class User(Base):
    __tablename__ = 'users'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(500))
    status: Mapped[UserStatus] = mapped_column(SAEnum(UserStatus, name='user_status'), default=UserStatus.active)
    risk_level: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RefreshSession(Base):
    __tablename__ = 'refresh_sessions'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    refresh_token_hash: Mapped[str] = mapped_column(String(64), index=True)
    jti: Mapped[str] = mapped_column(String(64), index=True)
    fingerprint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LimitProfile(Base):
    __tablename__ = 'limit_profiles'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    min_stake: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal('1.00'))
    max_stake: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal('1000.00'))
    max_open_bets: Mapped[int] = mapped_column(Integer, default=100)
    max_bets_per_day: Mapped[int] = mapped_column(Integer, default=500)
    daily_turnover_limit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal('10000.00'))
    max_event_exposure: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal('2000.00'))
    max_losses_per_day: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal('5000.00'))
    cooldown_seconds: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserLimitBinding(Base):
    __tablename__ = 'user_limit_binding'

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('limit_profiles.id', ondelete='RESTRICT'))
    overrides: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class Wallet(Base):
    __tablename__ = 'wallets'

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    currency: Mapped[str] = mapped_column(String(8), default='USD')
    balance: Mapped[Decimal] = mapped_column(Numeric(16, 2), default=Decimal('10000.00'))


class EventProjection(Base):
    __tablename__ = 'events_projection'

    event_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    provider_id: Mapped[str] = mapped_column(String(100), default='default')
    odds: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    odds_team1: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal('1.50'))
    odds_team2: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal('1.50'))
    team1_name: Mapped[str] = mapped_column(String(120), default='Team 1')
    team2_name: Mapped[str] = mapped_column(String(120), default='Team 2')
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[EventStatus] = mapped_column(SAEnum(EventStatus, name='event_status'), index=True)
    commission_mode: Mapped[CommissionMode] = mapped_column(
        SAEnum(CommissionMode, name='commission_mode'),
        default=CommissionMode.none,
    )
    commission_bps: Mapped[int] = mapped_column(Integer, default=0)
    version: Mapped[int] = mapped_column(BigInteger, default=0, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint('odds > 1', name='ck_events_projection_odds_gt_one'),
        CheckConstraint('odds_team1 > 1', name='ck_events_projection_odds_team1_gt_one'),
        CheckConstraint('odds_team2 > 1', name='ck_events_projection_odds_team2_gt_one'),
        CheckConstraint('commission_bps >= 0 AND commission_bps <= 10000', name='ck_events_projection_commission_bps'),
    )


class Bet(Base):
    __tablename__ = 'bets'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    event_id: Mapped[str] = mapped_column(ForeignKey('events_projection.event_id', ondelete='RESTRICT'), index=True)
    stake: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    odds_snapshot: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    selection: Mapped[BetSelection] = mapped_column(SAEnum(BetSelection, name='bet_selection'), index=True)
    commission_mode_snapshot: Mapped[CommissionMode] = mapped_column(SAEnum(CommissionMode, name='commission_mode_snapshot'))
    commission_bps_snapshot: Mapped[int] = mapped_column(Integer)
    status: Mapped[BetStatus] = mapped_column(SAEnum(BetStatus, name='bet_status'), index=True)
    payout_gross: Mapped[Decimal] = mapped_column(Numeric(16, 2), default=Decimal('0.00'))
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(16, 2), default=Decimal('0.00'))
    payout_net: Mapped[Decimal] = mapped_column(Numeric(16, 2), default=Decimal('0.00'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint('stake > 0', name='ck_bets_stake_positive'),
    )


class BetStatusHistory(Base):
    __tablename__ = 'bet_status_history'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    bet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('bets.id', ondelete='CASCADE'), index=True)
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32))
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IdempotencyKey(Base):
    __tablename__ = 'idempotency_keys'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    key: Mapped[str] = mapped_column(String(128))
    request_hash: Mapped[str] = mapped_column(String(64))
    response_json: Mapped[dict] = mapped_column(JSON)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint('user_id', 'key', name='uq_idempotency_user_key'),
    )


class ProcessedMessage(Base):
    __tablename__ = 'processed_messages'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(100))
    message_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
