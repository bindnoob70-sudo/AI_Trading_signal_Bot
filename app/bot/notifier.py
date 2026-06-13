"""Lightweight outbound notifier used by the scheduler and the webhook server."""

from __future__ import annotations

from telegram import Bot
from telegram.constants import ParseMode

from app.config import get_settings


async def send_message(text: str, chat_id: str | None = None) -> None:
    s = get_settings()
    chat = chat_id or s.telegram_chat_id
    if not (s.telegram_bot_token and chat):
        return
    bot = Bot(token=s.telegram_bot_token)
    await bot.send_message(chat_id=chat, text=text, parse_mode=ParseMode.HTML)
