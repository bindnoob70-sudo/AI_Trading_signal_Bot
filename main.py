"""Entry point.

Usage:
    python main.py bot       # run the Telegram bot (polling) + auto-scan + monitor
    python main.py webhook   # run the FastAPI TradingView webhook server
    python main.py scan      # one-off signal scan printed to console (no Telegram needed)
"""

from __future__ import annotations

import argparse

from app.config import get_settings
from app.utils.logger import get_logger

log = get_logger("main")


def run_bot() -> None:
    from app.bot.telegram_bot import build_application

    app = build_application()
    log.info("Starting Telegram bot (polling)...")
    app.run_polling(allowed_updates=["message"])


def run_webhook() -> None:
    import uvicorn

    s = get_settings()
    log.info("Starting webhook server on %s:%d", s.webhook_host, s.webhook_port)
    uvicorn.run("app.webhook.server:app", host=s.webhook_host, port=s.webhook_port, reload=False)


def run_scan() -> None:
    from app.bot import formatters as fmt
    from app.data.factory import build_provider
    from app.strategy import signal_engine

    provider = build_provider()
    signals = signal_engine.scan(provider)
    if not signals:
        print("No signals passed the filters this scan.")
        return
    for sig in signals:
        print(fmt.format_signal(sig))
        print("-" * 50)


def main() -> None:
    parser = argparse.ArgumentParser(description="Indian market Telegram trading signal bot")
    parser.add_argument("mode", choices=["bot", "webhook", "scan"], help="what to run")
    args = parser.parse_args()

    if args.mode == "bot":
        run_bot()
    elif args.mode == "webhook":
        run_webhook()
    else:
        run_scan()


if __name__ == "__main__":
    main()
