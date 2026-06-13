"""Paper / demo provider.

Generates realistic, deterministic-ish simulated market data so the whole
pipeline (indicators -> signal engine -> Telegram) can be exercised end-to-end
without any broker credentials. Swap DATA_PROVIDER=kite|angelone|upstox once you
have API keys.
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone

from app.data.base import MarketDataProvider
from app.models import Candle, MarketOverview, OptionChain, OptionLeg

# Rough spot anchors for common indices.
_ANCHORS = {
    "NIFTY": 23500.0,
    "BANKNIFTY": 51000.0,
    "FINNIFTY": 23000.0,
    "SENSEX": 77000.0,
}
_STRIKE_STEP = {"NIFTY": 50, "BANKNIFTY": 100, "FINNIFTY": 50, "SENSEX": 100}


class PaperProvider(MarketDataProvider):
    name = "paper"

    def __init__(self, seed: int | None = None) -> None:
        self._seed = seed
        self._cache: dict[tuple[str, str], list[Candle]] = {}

    def _anchor(self, symbol: str) -> float:
        return _ANCHORS.get(symbol.upper(), 1000.0)

    def _rng_for(self, symbol: str) -> random.Random:
        # Deterministic within the same wall-clock minute so candles, LTP and the
        # option chain stay mutually consistent for a single scan, but refresh
        # each minute to feel "live".
        minute = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
        base = self._seed if self._seed is not None else hash(minute)
        return random.Random(hash((base, symbol.upper())) & 0xFFFFFFFF)

    def get_candles(self, symbol: str, interval: str = "5minute", limit: int = 200) -> list[Candle]:
        minute = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
        key = (symbol.upper(), minute)
        if key in self._cache and len(self._cache[key]) >= limit:
            return self._cache[key][-limit:]
        self._rng = self._rng_for(symbol)
        base = self._anchor(symbol)
        # Pick a clear regime (up / down / range) so indicators line up the way a
        # real trending session would. The last few candles get a momentum push +
        # volume spike to emulate a breakout — this makes demo signals realistic.
        regime = self._rng.choice(["up", "up", "down", "range"])
        trend = {"up": 0.0011, "down": -0.0011, "range": 0.0}[regime]
        price = base
        now = datetime.now(timezone.utc)
        candles: list[Candle] = []
        for i in range(limit):
            momentum = 1.8 if i > limit - 6 else 1.0  # breakout push at the end
            drift = price * trend * momentum
            noise = price * self._rng.uniform(-0.0009, 0.0009)
            wave = price * 0.0006 * math.sin(i / 11.0)
            close = price + drift + noise + wave
            high = max(price, close) * (1 + abs(self._rng.uniform(0, 0.0008)))
            low = min(price, close) * (1 - abs(self._rng.uniform(0, 0.0008)))
            vol = self._rng.uniform(90_000, 160_000) * (2.0 if i > limit - 6 else 1.0)
            ts = now - timedelta(minutes=5 * (limit - i))
            candles.append(Candle(ts, round(price, 2), round(high, 2), round(low, 2), round(close, 2), round(vol)))
            price = close
        self._cache[key] = candles
        return candles

    def get_ltp(self, symbol: str) -> float:
        return self.get_candles(symbol)[-1].close

    def get_option_chain(self, symbol: str) -> OptionChain:
        spot = self.get_ltp(symbol)
        self._rng = self._rng_for(symbol)
        step = _STRIKE_STEP.get(symbol.upper(), 50)
        atm = round(spot / step) * step
        legs: list[OptionLeg] = []
        for k in range(-5, 6):
            strike = atm + k * step
            # Premiums roughly intrinsic + time value.
            ce_intrinsic = max(0.0, spot - strike)
            pe_intrinsic = max(0.0, strike - spot)
            tv = max(5.0, 120 - abs(k) * 12) + self._rng.uniform(-8, 8)
            legs.append(OptionLeg(strike, "CE", round(ce_intrinsic + tv, 2),
                                  oi=self._rng.uniform(1e5, 9e5),
                                  oi_change=self._rng.uniform(-5e4, 1.2e5),
                                  iv=self._rng.uniform(11, 22),
                                  volume=self._rng.uniform(1e4, 1e5)))
            legs.append(OptionLeg(strike, "PE", round(pe_intrinsic + tv, 2),
                                  oi=self._rng.uniform(1e5, 9e5),
                                  oi_change=self._rng.uniform(-5e4, 1.2e5),
                                  iv=self._rng.uniform(11, 22),
                                  volume=self._rng.uniform(1e4, 1e5)))
        return OptionChain(symbol=symbol.upper(), spot=spot, legs=legs)

    def get_market_overview(self) -> MarketOverview:
        trends = ["Bullish", "Bearish", "Sideways"]
        sectors = ["IT", "Banking", "Auto", "Pharma", "FMCG", "Metal", "Realty", "Energy"]
        vix = ["Low", "Normal", "Elevated", "High"]
        bias = ["Buying", "Selling", "Neutral"]
        strong, weak = self._rng.sample(sectors, 2)
        return MarketOverview(
            nifty_trend=self._rng.choice(trends),
            banknifty_trend=self._rng.choice(trends),
            strong_sector=strong,
            weak_sector=weak,
            india_vix=self._rng.choice(vix),
            fii_bias=self._rng.choice(bias),
            dii_bias=self._rng.choice(bias),
        )
