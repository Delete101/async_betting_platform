from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'line-provider'
    api_host: str = '0.0.0.0'
    api_port: int = 8001
    grpc_host: str = '0.0.0.0'
    grpc_port: int = 50051

    nats_url: str = 'nats://nats:4222'
    nats_stream: str = 'EVENTS'
    nats_subject_events_updated: str = 'events.updated'


settings = Settings()
