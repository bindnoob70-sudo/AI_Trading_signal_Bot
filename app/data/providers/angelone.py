"""Angel One SmartAPI provider.

Requires:  pip install smartapi-python pyotp
Env:       ANGEL_API_KEY, ANGEL_CLIENT_ID, ANGEL_PASSWORD, ANGEL_TOTP_SECRET

SmartAPI uses TOTP for session generation. This skeleton authenticates and maps
candle responses; option-chain assembly needs the scrip-master JSON (cache it).
"""

from __future__ import annotations

from datetime import datetime, timedelta

from app.config import get_settings
from app.data.base import MarketDataProvider
from app.models import Candle, MarketOverview, OptionChain
from app.utils.logger import get_logger

log = get_logger(__name__)


class AngelOneProvider(MarketDataProvider):
    name = "angelone"

    def __init__(self) -> None:
        try:
            import pyotp  # type: ignore
            from SmartApi import SmartConnect  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Run: pip install smartapi-python pyotp") from exc

        s = get_settings()
        if not (s.angel_api_key and s.angel_client_id and s.angel_password and s.angel_totp_secret):
            raise RuntimeError("Angel One credentials missing in .env")
        self._smart = SmartConnect(api_key=s.angel_api_key)
        totp = pyotp.TOTP(s.angel_totp_secret).now()
        session = self._smart.generateSession(s.angel_client_id, s.angel_password, totp)
        if not session.get("status"):
            raise RuntimeError(f"Angel One login failed: {session}")
        log.info("Angel One session established.")

    def get_candles(self, symbol: str, interval: str = "5minute", limit: int = 200) -> list[Candle]:
        # interval map example: FIVE_MINUTE, FIFTEEN_MINUTE, ONE_DAY
        interval_map = {"5minute": "FIVE_MINUTE", "15minute": "FIFTEEN_MINUTE", "day": "ONE_DAY"}
        to_dt = datetime.now()
        from_dt = to_dt - timedelta(days=10)
        params = {
            "exchange": "NSE",
            "symboltoken": self._token(symbol),
            "interval": interval_map.get(interval, "FIVE_MINUTE"),
            "fromdate": from_dt.strftime("%Y-%m-%d %H:%M"),
            "todate": to_dt.strftime("%Y-%m-%d %H:%M"),
        }
        resp = self._smart.getCandleData(params)
        rows = resp.get("data", [])
        candles = [
            Candle(datetime.fromisoformat(r[0]), r[1], r[2], r[3], r[4], r[5]) for r in rows
        ]
        return candles[-limit:]

    def _token(self, symbol: str) -> str:
        # Load Angel's OpenAPIScripMaster JSON, map symbol -> symboltoken, cache it.
        raise NotImplementedError("Map symbol to Angel symboltoken via the scrip master.")

    def get_ltp(self, symbol: str) -> float:
        raise NotImplementedError("Use smart.ltpData(exchange, tradingsymbol, symboltoken).")

    def get_option_chain(self, symbol: str) -> OptionChain:
        raise NotImplementedError("Assemble from scrip master + LTP quotes per strike.")

    def get_market_overview(self) -> MarketOverview:
        raise NotImplementedError("Wire your own market-overview source.")
