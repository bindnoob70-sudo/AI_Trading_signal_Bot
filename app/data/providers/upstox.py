"""Upstox provider.

Requires:  pip install upstox-python-sdk  (or just use the REST API via httpx)
Env:       UPSTOX_ACCESS_TOKEN

Upstox v2 exposes a convenient option-chain REST endpoint:
    GET https://api.upstox.com/v2/option/chain?instrument_key=...&expiry_date=...
This skeleton uses httpx so it works without the SDK installed.
"""

from __future__ import annotations

from datetime import datetime

import httpx

from app.config import get_settings
from app.data.base import MarketDataProvider
from app.models import Candle, MarketOverview, OptionChain, OptionLeg
from app.utils.logger import get_logger

log = get_logger(__name__)

_BASE = "https://api.upstox.com/v2"
_INSTRUMENT_KEY = {
    "NIFTY": "NSE_INDEX|Nifty 50",
    "BANKNIFTY": "NSE_INDEX|Nifty Bank",
    "FINNIFTY": "NSE_INDEX|Nifty Fin Service",
}


class UpstoxProvider(MarketDataProvider):
    name = "upstox"

    def __init__(self) -> None:
        s = get_settings()
        if not s.upstox_access_token:
            raise RuntimeError("UPSTOX_ACCESS_TOKEN missing in .env")
        self._headers = {
            "Authorization": f"Bearer {s.upstox_access_token}",
            "Accept": "application/json",
        }
        self._client = httpx.Client(base_url=_BASE, headers=self._headers, timeout=15)

    def _key(self, symbol: str) -> str:
        return _INSTRUMENT_KEY.get(symbol.upper(), f"NSE_EQ|{symbol.upper()}")

    def get_candles(self, symbol: str, interval: str = "5minute", limit: int = 200) -> list[Candle]:
        unit_map = {"5minute": ("minutes", "5"), "15minute": ("minutes", "15"), "day": ("days", "1")}
        unit, val = unit_map.get(interval, ("minutes", "5"))
        key = self._key(symbol)
        # Intraday endpoint returns most-recent candles.
        url = f"/historical-candle/intraday/{key}/{unit}/{val}"
        r = self._client.get(url)
        r.raise_for_status()
        rows = r.json()["data"]["candles"]
        candles = [
            Candle(datetime.fromisoformat(c[0]), c[1], c[2], c[3], c[4], c[5]) for c in rows
        ]
        candles.sort(key=lambda c: c.ts)
        return candles[-limit:]

    def get_ltp(self, symbol: str) -> float:
        key = self._key(symbol)
        r = self._client.get("/market-quote/ltp", params={"instrument_key": key})
        r.raise_for_status()
        data = r.json()["data"]
        return float(next(iter(data.values()))["last_price"])

    def get_option_chain(self, symbol: str, expiry_date: str | None = None) -> OptionChain:
        key = self._key(symbol)
        params = {"instrument_key": key}
        if expiry_date:
            params["expiry_date"] = expiry_date
        r = self._client.get("/option/chain", params=params)
        r.raise_for_status()
        data = r.json()["data"]
        spot = data[0]["underlying_spot_price"] if data else self.get_ltp(symbol)
        legs: list[OptionLeg] = []
        for row in data:
            strike = row["strike_price"]
            for opt_type, field in (("CE", "call_options"), ("PE", "put_options")):
                node = row.get(field, {})
                md = node.get("market_data", {})
                gk = node.get("option_greeks", {})
                legs.append(OptionLeg(
                    strike=strike,
                    option_type=opt_type,
                    last_price=md.get("ltp", 0.0),
                    oi=md.get("oi", 0.0),
                    oi_change=md.get("oi", 0.0) - md.get("prev_oi", 0.0),
                    iv=gk.get("iv", 0.0),
                    volume=md.get("volume", 0.0),
                ))
        return OptionChain(symbol=symbol.upper(), spot=spot, legs=legs)

    def get_market_overview(self) -> MarketOverview:
        raise NotImplementedError("Wire your own market-overview source.")

    def close(self) -> None:
        self._client.close()
