from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://isp:isp@localhost:5432/ispdb"

    jwt_secret: str = "change_me"
    jwt_issuer: str = "ispnet"
    jwt_audience: str = "ispnet-web"
    access_token_minutes: int = 30
    refresh_token_days: int = 14

    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"


settings = Settings()
