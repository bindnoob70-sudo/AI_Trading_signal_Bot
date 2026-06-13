"""Live trade monitoring: checks open trades against current price and emits
TARGET / STOP-LOSS alerts, updating the database."""

from __future__ import annotations

from app.bot import formatters as fmt
from app.bot.notifier import send_message
from app.data.base import MarketDataProvider
from app.models import TradeStatus
from app.storage import db
from app.utils.logger import get_logger

log = get_logger(__name__)


def _is_long(side: str) -> bool:
    return side in ("BUY", "BUY CE")


async def monitor_open_trades(provider: MarketDataProvider) -> None:
    for trade in db.open_trades():
        try:
            ltp = provider.get_ltp(trade.symbol)
        except Exception:
            log.exception("LTP fetch failed for %s", trade.symbol)
            continue

        long = _is_long(trade.side)
        pnl_pct = ((ltp - trade.entry) / trade.entry * 100) * (1 if long else -1)

        hit_sl = ltp <= trade.stop_loss if long else ltp >= trade.stop_loss
        hit_t2 = ltp >= trade.target2 if long else ltp <= trade.target2
        hit_t1 = ltp >= trade.target1 if long else ltp <= trade.target1

        if hit_sl:
            db.update_trade(trade.id, status=TradeStatus.STOPPED.value, pnl_pct=round(pnl_pct, 2))
            await send_message(fmt.format_stoploss(trade.symbol, trade.side, pnl_pct))
        elif hit_t2:
            db.update_trade(trade.id, status=TradeStatus.TARGET2.value, pnl_pct=round(pnl_pct, 2))
            await send_message(fmt.format_target_hit(trade.symbol, trade.side, 2, pnl_pct))
        elif hit_t1 and trade.status != TradeStatus.TARGET1.value:
            db.update_trade(trade.id, status=TradeStatus.TARGET1.value, pnl_pct=round(pnl_pct, 2))
            await send_message(fmt.format_target_hit(trade.symbol, trade.side, 1, pnl_pct))
