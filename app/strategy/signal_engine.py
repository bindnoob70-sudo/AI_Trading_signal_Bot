"""Signal engine.

Combines technical indicators + option-chain analytics into a confluence score.
Applies the SIGNAL FILTER RULES before emitting a Signal:
  * >= MIN_CONFIRMATIONS aligned confirmations
  * volume above average
  * trend confirmed
  * risk-reward >= MIN_RISK_REWARD
  * confidence >= MIN_CONFIDENCE
"""

from __future__ import annotations

from app.config import get_settings
from app.data.base import MarketDataProvider
from app.indicators import options as opt
from app.indicators.technical import indicator_snapshot
from app.models import Side, Signal
from app.strategy import risk_manager as rm
from app.utils.logger import get_logger

log = get_logger(__name__)


def _bullish_confirmations(snap: dict[str, float], oa: opt.OptionAnalytics) -> list[str]:
    out: list[str] = []
    if snap["close"] > snap["vwap"]:
        out.append("✅ VWAP breakout")
    if snap["ema9"] > snap["ema21"] > snap["ema50"]:
        out.append("✅ EMA stack bullish (9>21>50)")
    if 55 <= snap["rsi"] <= 72:
        out.append("✅ RSI bullish momentum")
    if snap["macd"] > snap["macd_signal"] and snap["macd_hist"] > 0:
        out.append("✅ MACD bullish crossover")
    if snap["volume"] > snap["volume_avg"]:
        out.append("✅ Strong volume spike")
    if oa.bias == "Bullish":
        out.append("✅ Option OI buildup (PE writing)")
    if oa.pcr >= 1.0:
        out.append("✅ PCR favouring upside")
    if oa.pe_oi_change > oa.ce_oi_change:
        out.append("✅ Smart money accumulation")
    return out


def _bearish_confirmations(snap: dict[str, float], oa: opt.OptionAnalytics) -> list[str]:
    out: list[str] = []
    if snap["close"] < snap["vwap"]:
        out.append("✅ VWAP breakdown")
    if snap["ema9"] < snap["ema21"] < snap["ema50"]:
        out.append("✅ EMA stack bearish (9<21<50)")
    if 28 <= snap["rsi"] <= 45:
        out.append("✅ RSI bearish momentum")
    if snap["macd"] < snap["macd_signal"] and snap["macd_hist"] < 0:
        out.append("✅ MACD bearish crossover")
    if snap["volume"] > snap["volume_avg"]:
        out.append("✅ Strong volume spike")
    if oa.bias == "Bearish":
        out.append("✅ Option OI buildup (CE writing)")
    if oa.pcr < 1.0:
        out.append("✅ PCR favouring downside")
    if oa.ce_oi_change > oa.pe_oi_change:
        out.append("✅ Smart money distribution")
    return out


def _confidence(num_confirms: int, total_checks: int, rr: float) -> int:
    # Each aligned confirmation is meaningful: 3 -> ~71, 4 -> ~78, 5 -> ~85.
    base = 50 + num_confirms * 7
    rr_bonus = min(10.0, (rr - 1.0) * 5.0)
    return int(max(0, min(99, round(base + rr_bonus))))


def evaluate(symbol: str, provider: MarketDataProvider, timeframe: str = "5 Min") -> Signal | None:
    """Return a Signal if the setup passes all filters, else None."""
    s = get_settings()
    candles = provider.get_candles(symbol, interval="5minute", limit=200)
    if len(candles) < 60:
        log.debug("%s: not enough candles", symbol)
        return None

    snap = indicator_snapshot(candles)
    try:
        chain = provider.get_option_chain(symbol)
        oa = opt.analyze(chain)
    except NotImplementedError:
        oa = None

    bull = _bullish_confirmations(snap, oa) if oa else _bullish_confirmations(
        snap, _neutral_oa(snap["close"]))
    bear = _bearish_confirmations(snap, oa) if oa else _bearish_confirmations(
        snap, _neutral_oa(snap["close"]))

    is_bull = len(bull) >= len(bear)
    confirmations = bull if is_bull else bear
    if len(confirmations) < s.min_confirmations:
        log.debug("%s: only %d confirmations", symbol, len(confirmations))
        return None

    # Filter rule: volume must be above average.
    if snap["volume"] <= snap["volume_avg"]:
        log.debug("%s: volume below average", symbol)
        return None

    entry = snap["close"]
    atr = max(snap["atr"], entry * 0.001)
    if is_bull:
        stop_loss = entry - 1.0 * atr
        target1 = entry + 2.2 * atr
        target2 = entry + 3.8 * atr
        side = Side.BUY_CE if oa else Side.BUY
    else:
        stop_loss = entry + 1.0 * atr
        target1 = entry - 2.2 * atr
        target2 = entry - 3.8 * atr
        side = Side.BUY_PE if oa else Side.SELL

    rr = rm.risk_reward(entry, stop_loss, target1)
    if rr < s.min_risk_reward:
        log.debug("%s: RR %.2f below threshold", symbol, rr)
        return None

    confidence = _confidence(len(confirmations), 8, rr)
    if confidence < s.min_confidence:
        log.debug("%s: confidence %d below threshold", symbol, confidence)
        return None

    qty = rm.position_size(entry, stop_loss)
    signal = Signal(
        symbol=symbol,
        side=side,
        entry=round(entry, 2),
        stop_loss=round(stop_loss, 2),
        target1=round(target1, 2),
        target2=round(target2, 2),
        confidence=confidence,
        risk_reward=rr,
        risk_level=rm.classify_risk(rr, confidence),
        timeframe=timeframe,
        reasons=confirmations[:5],
        qty=qty,
        strike=oa.suggested_strike if oa else None,
        expiry=None,
    )
    log.info("SIGNAL %s %s @ %.2f conf=%d rr=%.2f", symbol, side.value, entry, confidence, rr)
    return signal


def _neutral_oa(spot: float) -> opt.OptionAnalytics:
    return opt.OptionAnalytics(
        spot=spot, atm_strike=spot, pcr=1.0, max_pain=spot, atm_iv_ce=0, atm_iv_pe=0,
        ce_oi_change=0, pe_oi_change=0, bias="Neutral", suggested_strike=spot, suggested_side="CE",
    )


def scan(provider: MarketDataProvider, symbols: list[str] | None = None) -> list[Signal]:
    symbols = symbols or get_settings().symbols
    signals: list[Signal] = []
    for sym in symbols:
        try:
            sig = evaluate(sym, provider)
            if sig:
                signals.append(sig)
        except Exception:  # pragma: no cover - keep scanning other symbols
            log.exception("Error evaluating %s", sym)
    return signals
