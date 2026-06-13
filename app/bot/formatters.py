"""Telegram message formatting (matches the requested signal layout).

Supports English and Hindi via the LANGUAGE setting.
"""

from __future__ import annotations

from app.config import get_settings
from app.indicators.options import OptionAnalytics
from app.models import MarketOverview, Signal

DISCLAIMER_EN = (
    "\n\n⚠️ <i>Trading involves financial risk. Signals are probability-based "
    "and not guaranteed.</i>"
)
DISCLAIMER_HI = (
    "\n\n⚠️ <i>ट्रेडिंग में वित्तीय जोखिम है। सिग्नल संभावना-आधारित हैं, "
    "गारंटीड नहीं।</i>"
)


def _disclaimer() -> str:
    return DISCLAIMER_HI if get_settings().language == "hi" else DISCLAIMER_EN


def format_signal(sig: Signal) -> str:
    strike = f" {int(sig.strike)}" if sig.strike else ""
    reasons = "\n".join(sig.reasons)
    qty = f"\n📦 Suggested Qty: {sig.qty}" if sig.qty else ""
    return (
        "🚨 <b>TRADE ALERT</b> 🚨\n\n"
        f"📊 Symbol: <b>{sig.symbol}{strike}</b>\n"
        f"📈 Signal: <b>{sig.side.value}</b>\n"
        f"🎯 Entry: {sig.entry}\n"
        f"🛑 Stop Loss: {sig.stop_loss}\n"
        f"💰 Target 1: {sig.target1}\n"
        f"💰 Target 2: {sig.target2}\n"
        f"⚖️ Risk:Reward: 1:{sig.risk_reward}\n"
        f"🔥 Confidence: {sig.confidence}%{qty}\n\n"
        "📌 Reasons:\n"
        f"{reasons}\n\n"
        f"⚠️ Risk Level: {sig.risk_level.value}\n"
        f"⏰ Timeframe: {sig.timeframe}"
        f"{_disclaimer()}"
    )


def format_target_hit(symbol: str, side: str, which: int, profit_pct: float) -> str:
    return (
        "✅ <b>TARGET HIT</b>\n\n"
        f"📊 {symbol} {side}\n"
        f"🎯 Target {which} Achieved\n\n"
        f"Profit: +{profit_pct:.1f}%\n\n"
        "Trail SL to Cost."
    )


def format_stoploss(symbol: str, side: str, loss_pct: float) -> str:
    return (
        "❌ <b>STOP LOSS HIT</b>\n\n"
        f"📊 {symbol} {side}\n\n"
        f"Loss Controlled at {loss_pct:.1f}%.\n\n"
        "Wait for next setup."
    )


def format_market_overview(o: MarketOverview) -> str:
    return (
        "📢 <b>MARKET UPDATE</b>\n\n"
        f"📈 NIFTY Trend: {o.nifty_trend}\n"
        f"📈 BANKNIFTY Trend: {o.banknifty_trend}\n"
        f"🔥 Strong Sector: {o.strong_sector}\n"
        f"⚠️ Weak Sector: {o.weak_sector}\n"
        f"📊 India VIX: {o.india_vix}\n\n"
        "Institutional Bias:\n"
        f"FII: {o.fii_bias}\n"
        f"DII: {o.dii_bias}"
    )


def format_oi(symbol: str, oa: OptionAnalytics) -> str:
    return (
        f"📊 <b>{symbol} OPTION CHAIN</b>\n\n"
        f"Spot: {oa.spot:.2f}\n"
        f"ATM Strike: {int(oa.atm_strike)}\n"
        f"PCR (OI): {oa.pcr}\n"
        f"Max Pain: {int(oa.max_pain)}\n"
        f"ATM IV  CE: {oa.atm_iv_ce:.1f}  |  PE: {oa.atm_iv_pe:.1f}\n"
        f"CE OI Δ: {oa.ce_oi_change:,}\n"
        f"PE OI Δ: {oa.pe_oi_change:,}\n\n"
        f"📌 Bias: <b>{oa.bias}</b>\n"
        f"👉 Suggested: {int(oa.suggested_strike)} {oa.suggested_side}"
    )


def format_positions(trades: list) -> str:
    if not trades:
        return "📭 No active positions."
    lines = ["📂 <b>ACTIVE POSITIONS</b>\n"]
    for t in trades:
        lines.append(
            f"• {t.symbol} {t.side} | Entry {t.entry} | SL {t.stop_loss} "
            f"| T1 {t.target1} | PnL {t.pnl_pct:.1f}% | {t.status}"
        )
    return "\n".join(lines)


def format_summary(s: dict) -> str:
    return (
        "📈 <b>DAILY PERFORMANCE</b>\n\n"
        f"🗓️ {s['date']}\n"
        f"Total Signals: {s['total']}\n"
        f"✅ Wins: {s['wins']}\n"
        f"❌ Losses: {s['losses']}\n"
        f"📂 Open: {s['open']}\n"
        f"🏆 Win Rate: {s['win_rate']}%\n"
        f"💰 Net: {s['net_pct']:+.1f}%"
    )
