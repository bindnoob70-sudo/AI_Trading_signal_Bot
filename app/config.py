"""Centralised, type-safe configuration loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Telegram
    telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str = Field(default="", alias="TELEGRAM_CHAT_ID")

    # Data provider
    data_provider: str = Field(default="paper", alias="DATA_PROVIDER")

    # Zerodha
    kite_api_key: str = Field(default="", alias="KITE_API_KEY")
    kite_api_secret: str = Field(default="", alias="KITE_API_SECRET")
    kite_access_token: str = Field(default="", alias="KITE_ACCESS_TOKEN")

    # Angel One
    angel_api_key: str = Field(default="", alias="ANGEL_API_KEY")
    angel_client_id: str = Field(default="", alias="ANGEL_CLIENT_ID")
    angel_password: str = Field(default="", alias="ANGEL_PASSWORD")
    angel_totp_secret: str = Field(default="", alias="ANGEL_TOTP_SECRET")

    # Upstox
    upstox_api_key: str = Field(default="", alias="UPSTOX_API_KEY")
    upstox_api_secret: str = Field(default="", alias="UPSTOX_API_SECRET")
    upstox_access_token: str = Field(default="", alias="UPSTOX_ACCESS_TOKEN")

    # Webhook
    webhook_secret: str = Field(default="change-me", alias="WEBHOOK_SECRET")
    webhook_host: str = Field(default="0.0.0.0", alias="WEBHOOK_HOST")
    webhook_port: int = Field(default=8000, alias="WEBHOOK_PORT")

    # Risk
    max_risk_per_trade: float = Field(default=0.01, alias="MAX_RISK_PER_TRADE")
    min_risk_reward: float = Field(default=2.0, alias="MIN_RISK_REWARD")
    min_confirmations: int = Field(default=3, alias="MIN_CONFIRMATIONS")
    min_confidence: int = Field(default=70, alias="MIN_CONFIDENCE")
    capital: float = Field(default=100_000, alias="CAPITAL")

    # Universe
    watchlist: str = Field(default="NIFTY,BANKNIFTY,FINNIFTY", alias="WATCHLIST")

    # Storage
    database_url: str = Field(default="sqlite:///./signals.db", alias="DATABASE_URL")

    # Scheduler
    scan_interval_seconds: int = Field(default=60, alias="SCAN_INTERVAL_SECONDS")

    # Misc
    language: str = Field(default="en", alias="LANGUAGE")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @property
    def symbols(self) -> list[str]:
        return [s.strip().upper() for s in self.watchlist.split(",") if s.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
