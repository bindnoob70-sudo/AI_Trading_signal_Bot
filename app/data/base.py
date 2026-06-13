"""Abstract market-data provider interface.

Every concrete broker integration (Kite, AngelOne, Upstox) implements this
interface so the rest of the codebase stays broker-agnostic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.models import Candle, MarketOverview, OptionChain


class MarketDataProvider(ABC):
    name: str = "base"

    @abstractmethod
    def get_candles(self, symbol: str, interval: str = "5minute", limit: int = 200) -> list[Candle]:
        """Return recent OHLCV candles, oldest first."""

    @abstractmethod
    def get_ltp(self, symbol: str) -> float:
        """Last traded price for a symbol."""

    @abstractmethod
    def get_option_chain(self, symbol: str) -> OptionChain:
        """Full option chain snapshot for an index/stock."""

    @abstractmethod
    def get_market_overview(self) -> MarketOverview:
        """High-level market context (trends, VIX, FII/DII bias)."""

    def close(self) -> None:  # optional cleanup hook
        return None
