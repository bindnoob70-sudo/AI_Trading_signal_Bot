"""Zerodha Kite Connect provider.

Requires:  pip install kiteconnect
Env:       KITE_API_KEY, KITE_ACCESS_TOKEN

Token generation flow (run once per day, access token expires daily):
    1. Build login URL: kite.login_url()
    2. User logs in -> redirected with request_token
    3. data = kite.generate_session(request_token, api_secret)
    4. Save data["access_token"] to .env

This class maps Kite responses onto the broker-agnostic models. Instrument-token
lookups are simplified; for production load the full instruments dump and cache it.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.config import get_settings
from app.data.base import MarketDataProvider
from app.models import Candle, MarketOverview, OptionChain, OptionLeg
from app.utils.logger import get_logger

log = get_logger(__name__)

_EXCHANGE = "NFO"
_INDEX_TRADINGSYMBOL = {
    "NIFTY": "NSE:NIFTY 50",
    "BANKNIFTY": "NSE:NIFTY BANK",
    "FINNIFTY": "NSE:NIFTY FIN SERVICE",
}
_INTERVAL_MAP = {"5minute": "5minute", "15minute": "15minute", "day": "day"}


class KiteProvider(MarketDataProvider):
    name = "kite"

    def __init__(self) -> None:
        try:
            from kiteconnect import KiteConnect  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("kiteconnect not installed. Run: pip install kiteconnect") from exc

        s = get_settings()
        if not (s.kite_api_key and s.kite_access_token):
            raise RuntimeError("KITE_API_KEY / KITE_ACCESS_TOKEN missing in .env")
        self._kite = KiteConnect(api_key=s.kite_api_key)
        self._kite.set_access_token(s.kite_access_token)
        self._instruments: dict[str, int] = {}

    def _resolve_token(self, tradingsymbol: str) -> int:
        if tradingsymbol in self._instruments:
            return self._instruments[tradingsymbol]
        # ltp() also returns instrument_token, cheaper than the full dump.
        data = self._kite.ltp([tradingsymbol])
        token = int(data[tradingsymbol]["instrument_token"])
        self._instruments[tradingsymbol] = token
        return token

    def get_candles(self, symbol: str, interval: str = "5minute", limit: int = 200) -> list[Candle]:
        ts = _INDEX_TRADINGSYMBOL.get(symbol.upper(), f"NSE:{symbol.upper()}")
        token = self._resolve_token(ts)
        kite_interval = _INTERVAL_MAP.get(interval, "5minute")
        to_dt = datetime.now(timezone.utc)
        from_dt = to_dt - timedelta(days=10)
        rows = self._kite.historical_data(token, from_dt, to_dt, kite_interval)
        candles = [
            Candle(r["date"], r["open"], r["high"], r["low"], r["close"], r["volume"])
            for r in rows
        ]
        return candles[-limit:]

    def get_ltp(self, symbol: str) -> float:
        ts = _INDEX_TRADINGSYMBOL.get(symbol.upper(), f"NSE:{symbol.upper()}")
        return float(self._kite.ltp([ts])[ts]["last_price"])

    def get_option_chain(self, symbol: str) -> OptionChain:
        # Production: filter the NFO instruments dump for this underlying & nearest
        # expiry, then batch-quote the strikes. Left as an integration point.
        raise NotImplementedError(
            "Kite option-chain assembly requires the NFO instruments dump. "
            "See README 'Option chain' section."
        )

    def get_market_overview(self) -> MarketOverview:
        raise NotImplementedError("Market overview aggregation is broker-independent; wire your own source.")
