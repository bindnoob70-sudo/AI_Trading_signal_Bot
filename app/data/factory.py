"""Select the active market-data provider from configuration."""

from __future__ import annotations

from app.config import get_settings
from app.data.base import MarketDataProvider
from app.utils.logger import get_logger

log = get_logger(__name__)


def build_provider() -> MarketDataProvider:
    provider = get_settings().data_provider.lower()
    log.info("Using market data provider: %s", provider)

    if provider == "paper":
        from app.data.providers.paper import PaperProvider
        return PaperProvider()
    if provider == "kite":
        from app.data.providers.kite import KiteProvider
        return KiteProvider()
    if provider == "angelone":
        from app.data.providers.angelone import AngelOneProvider
        return AngelOneProvider()
    if provider == "upstox":
        from app.data.providers.upstox import UpstoxProvider
        return UpstoxProvider()

    raise ValueError(f"Unknown DATA_PROVIDER '{provider}'. Use paper|kite|angelone|upstox.")
