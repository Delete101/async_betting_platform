from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.schemas import EventCreate, EventStatus, EventUpdate
from app.store import EventStore


@pytest.mark.asyncio
async def test_event_create_uses_two_sided_odds() -> None:
    store = EventStore()
    deadline = datetime.now(timezone.utc) + timedelta(hours=1)

    event = await store.create_event(
        EventCreate(
            event_id='match-1',
            team1_name='Falcons',
            team2_name='Sharks',
            odds_team1=Decimal('1.85'),
            odds_team2=Decimal('2.15'),
            deadline_at=deadline,
        )
    )

    assert event.event_id == 'match-1'
    assert event.odds_team1 == Decimal('1.85')
    assert event.odds_team2 == Decimal('2.15')
    assert event.team1_name == 'Falcons'
    assert event.team2_name == 'Sharks'
    assert event.status == EventStatus.pending


@pytest.mark.asyncio
async def test_event_create_uses_legacy_odds_fallback() -> None:
    store = EventStore()
    deadline = datetime.now(timezone.utc) + timedelta(hours=1)

    event = await store.create_event(
        EventCreate(
            event_id='match-2',
            odds=Decimal('1.92'),
            deadline_at=deadline,
        )
    )

    assert event.odds_team1 == Decimal('1.92')
    assert event.odds_team2 == Decimal('1.92')


@pytest.mark.asyncio
async def test_event_update_changes_status_and_odds() -> None:
    store = EventStore()
    deadline = datetime.now(timezone.utc) + timedelta(hours=2)

    await store.create_event(
        EventCreate(
            event_id='match-3',
            team1_name='A',
            team2_name='B',
            odds_team1=Decimal('1.70'),
            odds_team2=Decimal('2.30'),
            deadline_at=deadline,
        )
    )

    updated = await store.update_event(
        'match-3',
        EventUpdate(
            status=EventStatus.team2_win,
            odds_team2=Decimal('2.10'),
        ),
    )

    assert updated.status == EventStatus.team2_win
    assert updated.odds_team2 == Decimal('2.10')


@pytest.mark.asyncio
async def test_active_events_returns_only_pending_before_deadline() -> None:
    store = EventStore()
    now = datetime.now(timezone.utc)

    await store.create_event(
        EventCreate(
            event_id='active-1',
            odds=Decimal('1.50'),
            deadline_at=now + timedelta(minutes=30),
        )
    )
    await store.create_event(
        EventCreate(
            event_id='expired-1',
            odds=Decimal('1.80'),
            deadline_at=now - timedelta(minutes=1),
        )
    )

    active_events, _ = await store.get_active_events(now)
    assert [event.event_id for event in active_events] == ['active-1']
