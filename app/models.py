"""Domain models shared across the app."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class Side(str, Enum):
    BUY_CE = "BUY CE"
    BUY_PE = "BUY PE"
    SELL_CE = "SELL CE"
    SELL_PE = "SELL PE"
    BUY = "BUY"
    SELL = "SELL"


class RiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TradeStatus(str, Enum):
    OPEN = "OPEN"
    TARGET1 = "TARGET1"
    TARGET2 = "TARGET2"
    STOPPED = "STOPPED"
    CLOSED = "CLOSED"


@dataclass
class Candle:
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class OptionLeg:
    strike: float
    option_type: str  # "CE" or "PE"
    last_price: float
    oi: float
    oi_change: float
    iv: float
    volume: float


@dataclass
class OptionChain:
    symbol: str
    spot: float
    legs: list[OptionLeg] = field(default_factory=list)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Signal:
    symbol: str
    side: Side
    entry: float
    stop_loss: float
    target1: float
    target2: float
    confidence: int
    risk_reward: float
    risk_level: RiskLevel
    timeframe: str
    reasons: list[str] = field(default_factory=list)
    qty: int = 0
    strike: Optional[float] = None
    expiry: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def risk_per_unit(self) -> float:
        return abs(self.entry - self.stop_loss)


@dataclass
class MarketOverview:
    nifty_trend: str
    banknifty_trend: str
    strong_sector: str
    weak_sector: str
    india_vix: str
    fii_bias: str
    dii_bias: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
