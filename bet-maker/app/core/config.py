from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'bet-maker'
    api_host: str = '0.0.0.0'
    api_port: int = 8000

    database_url: str = 'postgresql+asyncpg://postgres:postgres@postgres:5432/betmaker'
    redis_url: str = 'redis://redis:6379/0'

    line_provider_grpc_target: str = 'line-provider:50051'
    nats_url: str = 'nats://nats:4222'
    nats_stream: str = 'EVENTS'
    nats_subject_events_updated: str = 'events.updated'
    nats_consumer_name: str = 'bet_maker_events_projection'

    jwt_secret: str = 'change-me-please'
    jwt_algorithm: str = 'HS256'
    access_ttl_minutes: int = 15
    refresh_ttl_days: int = 14

    idempotency_ttl_seconds: int = 86_400

    sync_interval_seconds: float = 2.0
    settlement_interval_seconds: float = 2.0

    rate_limit_bets_per_window: int = 5
    rate_limit_window_seconds: int = 1


settings = Settings()
