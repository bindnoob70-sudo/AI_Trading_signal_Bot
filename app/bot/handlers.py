"""Telegram command handlers."""

from __future__ import annotations

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from app.bot import formatters as fmt
from app.config import get_settings
from app.data.factory import build_provider
from app.indicators import options as opt
from app.indicators.technical import indicator_snapshot
from app.storage import db
from app.strategy import signal_engine
from app.utils.logger import get_logger

log = get_logger(__name__)

# One shared provider instance for command handlers.
_provider = None


def provider():
    global _provider
    if _provider is None:
        _provider = build_provider()
    return _provider


async def _reply(update: Update, text: str) -> None:
    await update.effective_message.reply_text(text, parse_mode=ParseMode.HTML)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = (
        "🤖 <b>Indian Market Signal Bot</b>\n\n"
        "Commands:\n"
        "/signals — latest signals\n"
        "/market — market overview\n"
        "/nifty — NIFTY analysis\n"
        "/banknifty — BANKNIFTY analysis\n"
        "/oi <SYMBOL> — option chain analysis\n"
        "/positions — active trades\n"
        "/summary — daily performance\n"
        "/settings — risk settings\n\n"
        "⚠️ <i>Signals are probability-based, not financial advice.</i>"
    )
    await _reply(update, msg)


async def signals(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    found = signal_engine.scan(provider())
    if not found:
        await _reply(update, "🔍 No high-probability setups right now. Patience pays.")
        return
    for sig in found:
        db.save_signal(sig)
        await _reply(update, fmt.format_signal(sig))


async def market(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        overview = provider().get_market_overview()
        await _reply(update, fmt.format_market_overview(overview))
    except NotImplementedError:
        await _reply(update, "Market overview source not configured for this provider.")


async def _symbol_analysis(update: Update, symbol: str) -> None:
    p = provider()
    candles = p.get_candles(symbol, limit=200)
    snap = indicator_snapshot(candles)
    trend = "Bullish" if snap["ema9"] > snap["ema21"] else "Bearish"
    msg = (
        f"📊 <b>{symbol} ANALYSIS</b>\n\n"
        f"LTP: {snap['close']:.2f}\n"
        f"VWAP: {snap['vwap']:.2f}\n"
        f"EMA9/21/50: {snap['ema9']:.1f} / {snap['ema21']:.1f} / {snap['ema50']:.1f}\n"
        f"RSI: {snap['rsi']:.1f}\n"
        f"MACD: {snap['macd']:.2f} (sig {snap['macd_signal']:.2f})\n"
        f"ATR: {snap['atr']:.2f}\n"
        f"Volume vs Avg: {snap['volume']:.0f} / {snap['volume_avg']:.0f}\n\n"
        f"📌 Short-term trend: <b>{trend}</b>"
    )
    await _reply(update, msg)


async def nifty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _symbol_analysis(update, "NIFTY")


async def banknifty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _symbol_analysis(update, "BANKNIFTY")


async def oi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    symbol = (context.args[0].upper() if context.args else "NIFTY")
    try:
        chain = provider().get_option_chain(symbol)
        await _reply(update, fmt.format_oi(symbol, opt.analyze(chain)))
    except NotImplementedError:
        await _reply(update, f"Option chain not available for provider '{get_settings().data_provider}'.")


async def positions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _reply(update, fmt.format_positions(db.open_trades()))


async def summary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _reply(update, fmt.format_summary(db.daily_summary()))


async def settings_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    s = get_settings()
    msg = (
        "⚙️ <b>RISK SETTINGS</b>\n\n"
        f"Capital: ₹{s.capital:,.0f}\n"
        f"Max risk/trade: {s.max_risk_per_trade*100:.1f}%\n"
        f"Min Risk:Reward: 1:{s.min_risk_reward}\n"
        f"Min confirmations: {s.min_confirmations}\n"
        f"Min confidence: {s.min_confidence}%\n"
        f"Provider: {s.data_provider}\n"
        f"Watchlist: {', '.join(s.symbols)}\n"
        f"Language: {s.language}"
    )
    await _reply(update, msg)
