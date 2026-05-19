# Async Betting Platform (FastAPI, Python 3.10)

Небольшая betting-система из двух независимых сервисов:
- `line-provider` — источник событий и коэффициентов.
- `bet-maker` — приём/хранение/расчёт пользовательских ставок.

## 1) Сервисы и их ответственность
### `line-provider`
- Хранит события (в текущей версии — в памяти процесса).
- Даёт API для создания/обновления событий.
- Публикует изменения событий в NATS JetStream (`events.updated`).
- Отдаёт данные по gRPC для `bet-maker`.

### `bet-maker`
- Даёт пользовательский API: auth, события для ставок, постановка ставки, история ставок.
- Хранит ставки/пользователей/лимиты в PostgreSQL.
- Имеет фоновые воркеры:
  - синхронизация проекции событий,
  - подписка на NATS,
  - settlement (перевод `pending` -> `won/lost`).

### `frontend`
- Веб-интерфейс для операторских сценариев.
- Позволяет:
  - зарегистрироваться/войти,
  - создать событие,
  - выбрать команду для ставки,
  - поставить ставку,
  - проверить историю ставок.

## 2) Стек и почему именно он
- `Python 3.10`
  - соответствует требованию ТЗ.
- `FastAPI + Uvicorn`
  - быстрый async web-слой, удобные схемы и OpenAPI.
- `PostgreSQL + SQLAlchemy Async + Alembic`
  - надёжное хранение ставок и пользователей, транзакции и миграции схемы.
- `Redis`
  - быстрый rate-limit и burst-защита.
- `gRPC + ProtoBuf`
  - типизированный и производительный RPC между сервисами.
- `NATS JetStream`
  - event-driven доставка изменений по событиям с durable-подпиской.
- `Docker Compose`
  - единый локальный запуск всей инфраструктуры.

## 3) Где что лежит (UI, backend, infra)
- UI: `frontend/index.html`
- `line-provider` backend: `line-provider/app`
- `bet-maker` backend: `bet-maker/app`
- gRPC контракт: `proto/line_provider.proto`
- миграции: `bet-maker/alembic/versions`
- compose/infra: `docker-compose.yml`
- команды/автоматизация: `Makefile`

## 4) Как сервисы общаются
### Синхронный канал (RPC)
`bet-maker` -> `line-provider` по gRPC:
- `GetActiveEvents`
- `GetEventsChangedSince`
- `GetEventsByIds`

Контракт описан в `proto/line_provider.proto`.

### Асинхронный канал (event bus)
`line-provider` публикует `events.updated` в NATS JetStream.
`bet-maker` consumer читает события и обновляет локальную `events_projection`.

### Почему оба канала
- gRPC: актуализация по запросу/батчам.
- NATS: push-обновления почти в реальном времени.
- Вместе дают баланс надёжности и задержки.

## 5) API (кратко)
### Bet Maker (`http://localhost:8000`)
- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`
- `GET /events`
- `POST /bets` (нужны `Authorization` + `Idempotency-Key`)
- `GET /bets`

### Line Provider (`http://localhost:8001`)
- `GET /events`
- `POST /events`
- `PATCH /events/{event_id}`
- `GET /events/active`

UI: `http://localhost:8080`

## 6) Денежная математика
- Все расчёты через `Decimal`.
- Промежуточные шаги комиссии не округляются.
- Приведение к денежному шагу (`0.01`) делается только на границе записи (wallet/DB).
- Используется консервативная политика `ROUND_DOWN`.

## 7) Миграции Alembic
### Локально
```bash
make bm-alembic-upgrade
make bm-alembic-downgrade
make bm-alembic-revision MSG="your migration message"
```

### Через Docker
```bash
make bm-alembic-upgrade-docker
make bm-alembic-downgrade-docker
make bm-alembic-revision-docker MSG="your migration message"
```

`make bm-alembic-upgrade` умеет fallback на Docker, если локально нет `alembic`.

## 8) Автотесты
Покрытие включает unit и logic-тесты:
- `line-provider/tests/test_schemas_and_store.py`
  - валидация схем событий,
  - создание/апдейт,
  - active events фильтрация.
- `bet-maker/tests/test_security.py`
  - hash/verify пароля,
  - JWT access/refresh roundtrip.
- `bet-maker/tests/test_bet_schema.py`
  - схема запроса ставки, выбор стороны (`team1_win`/`team2_win`).
- `bet-maker/tests/test_settlement_commission.py`
  - комиссия и денежное приведение.

### Команды
```bash
make test
make test-summary
make test-coverage
make test-line-provider
make test-bet-maker
make test-line-provider-cov
make test-bet-maker-cov
```

`make test*` умеют fallback на контейнер `python:3.10`, если локально нет `pytest`.

## 9) Запуск проекта
```bash
docker compose up --build
```

Сервисы:
- Bet Maker API: `http://localhost:8000`
- Line Provider API: `http://localhost:8001`
- Frontend UI: `http://localhost:8080`

## 10) Эксплуатационные заметки
- `line-provider` хранит события in-memory.
  - после рестарта контейнера события нужно создать заново.
- Интеграционные e2e-проверки с реальными Postgres/NATS/gRPC пока не вынесены в единый автоматизированный pipeline.
