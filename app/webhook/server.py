"""FastAPI webhook server for TradingView alerts.

TradingView -> POST /webhook/tradingview with a JSON body like:

    {
      "secret": "your-WEBHOOK_SECRET",
      "symbol": "BANKNIFTY",
      "action": "BUY CE",
      "entry": 525,
      "stop_loss": 495,
      "target1": 560,
      "target2": 590,
      "confidence": 87,
      "timeframe": "5 Min",
      "reasons": ["VWAP breakout", "OI buildup"],
      "validate": true
    }

If "validate" is true the AI signal engine re-checks the setup before alerting
(the AUTOMATION FLOW: webhook -> AI validation -> risk filter -> alert).
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.bot import formatters as fmt
from app.bot.notifier import send_message
from app.config import get_settings
from app.data.factory import build_provider
from app.models import RiskLevel, Side, Signal
from app.storage import db
from app.strategy import risk_manager as rm
from app.strategy import signal_engine
from app.utils.logger import get_logger

log = get_logger(__name__)
app = FastAPI(title="Trading Signal Bot Webhook", version="0.1.0")

_provider = None


def provider():
    global _provider
    if _provider is None:
        _provider = build_provider()
    return _provider


class TVAlert(BaseModel):
    secret: str
    symbol: str
    action: str = Field(description="BUY CE | BUY PE | BUY | SELL ...")
    entry: float
    stop_loss: float
    target1: float
    target2: float | None = None
    confidence: int = 70
    timeframe: str = "5 Min"
    reasons: list[str] = Field(default_factory=list)
    validate: bool = True


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "provider": get_settings().data_provider}


@app.post("/webhook/tradingview")
async def tradingview(alert: TVAlert) -> dict:
    s = get_settings()
    if alert.secret != s.webhook_secret:
        raise HTTPException(status_code=401, detail="invalid secret")

    # ---- AI validation step (optional) ----
    if alert.validate:
        engine_sig = signal_engine.evaluate(alert.symbol, provider())
        if engine_sig is None:
            log.info("Webhook for %s rejected by AI validation engine", alert.symbol)
            return {"accepted": False, "reason": "failed AI validation / risk filter"}

    # ---- Risk filter ----
    target2 = alert.target2 or (alert.entry + 1.75 * (alert.target1 - alert.entry))
    rr = rm.risk_reward(alert.entry, alert.stop_loss, alert.target1)
    if rr < s.min_risk_reward:
        return {"accepted": False, "reason": f"risk-reward {rr} below {s.min_risk_reward}"}

    try:
        side = Side(alert.action.upper())
    except ValueError:
        side = Side.BUY if "BUY" in alert.action.upper() else Side.SELL

    sig = Signal(
        symbol=alert.symbol.upper(),
        side=side,
        entry=alert.entry,
        stop_loss=alert.stop_loss,
        target1=alert.target1,
        target2=round(target2, 2),
        confidence=alert.confidence,
        risk_reward=rr,
        risk_level=rm.classify_risk(rr, alert.confidence),
        timeframe=alert.timeframe,
        reasons=[f"✅ {r}" for r in alert.reasons] or ["✅ TradingView strategy trigger"],
        qty=rm.position_size(alert.entry, alert.stop_loss),
    )
    trade_id = db.save_signal(sig)
    await send_message(fmt.format_signal(sig))
    return {"accepted": True, "trade_id": trade_id, "risk_reward": rr}
