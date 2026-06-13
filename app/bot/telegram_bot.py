"""Builds the python-telegram-bot Application, registers commands and the
auto-scan + trade-monitor background jobs."""

from __future__ import annotations

from telegram.ext import Application, CommandHandler, ContextTypes

from app.bot import formatters as fmt
from app.bot import handlers
from app.config import get_settings
from app.storage import db
from app.strategy import monitor, signal_engine
from app.utils.logger import get_logger

log = get_logger(__name__)


async def _auto_scan_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    s = get_settings()
    if not s.telegram_chat_id:
        return
    found = signal_engine.scan(handlers.provider())
    for sig in found:
        db.save_signal(sig)
        await context.bot.send_message(
            chat_id=s.telegram_chat_id, text=fmt.format_signal(sig), parse_mode="HTML"
        )


async def _monitor_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    await monitor.monitor_open_trades(handlers.provider())


def build_application() -> Application:
    s = get_settings()
    if not s.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN missing in .env")

    db.init_db()
    app = Application.builder().token(s.telegram_bot_token).build()

    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CommandHandler("signals", handlers.signals))
    app.add_handler(CommandHandler("market", handlers.market))
    app.add_handler(CommandHandler("nifty", handlers.nifty))
    app.add_handler(CommandHandler("banknifty", handlers.banknifty))
    app.add_handler(CommandHandler("oi", handlers.oi))
    app.add_handler(CommandHandler("positions", handlers.positions))
    app.add_handler(CommandHandler("summary", handlers.summary))
    app.add_handler(CommandHandler("settings", handlers.settings_cmd))

    if app.job_queue is not None:
        app.job_queue.run_repeating(_auto_scan_job, interval=s.scan_interval_seconds, first=10)
        app.job_queue.run_repeating(_monitor_job, interval=max(30, s.scan_interval_seconds // 2), first=20)

    return app
