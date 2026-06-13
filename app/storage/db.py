"""SQLAlchemy storage for emitted signals / live trades and performance stats."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Float, Integer, String, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.config import get_settings
from app.models import Signal, TradeStatus


class Base(DeclarativeBase):
    pass


class Trade(Base):
    __tablename__ = "trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32))
    side: Mapped[str] = mapped_column(String(16))
    entry: Mapped[float] = mapped_column(Float)
    stop_loss: Mapped[float] = mapped_column(Float)
    target1: Mapped[float] = mapped_column(Float)
    target2: Mapped[float] = mapped_column(Float)
    confidence: Mapped[int] = mapped_column(Integer)
    risk_reward: Mapped[float] = mapped_column(Float)
    qty: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(16), default=TradeStatus.OPEN.value)
    pnl_pct: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[str] = mapped_column(String(40))
    closed_at: Mapped[str] = mapped_column(String(40), default="")


_engine = None


def init_db():
    global _engine
    if _engine is None:
        _engine = create_engine(get_settings().database_url, future=True)
        Base.metadata.create_all(_engine)
    return _engine


def save_signal(sig: Signal) -> int:
    engine = init_db()
    with Session(engine) as session:
        trade = Trade(
            symbol=sig.symbol,
            side=sig.side.value,
            entry=sig.entry,
            stop_loss=sig.stop_loss,
            target1=sig.target1,
            target2=sig.target2,
            confidence=sig.confidence,
            risk_reward=sig.risk_reward,
            qty=sig.qty,
            status=TradeStatus.OPEN.value,
            created_at=sig.created_at.isoformat(),
        )
        session.add(trade)
        session.commit()
        return trade.id


def open_trades() -> list[Trade]:
    engine = init_db()
    with Session(engine) as session:
        rows = session.scalars(
            select(Trade).where(Trade.status == TradeStatus.OPEN.value)
        ).all()
        return list(rows)


def update_trade(trade_id: int, *, status: str, pnl_pct: float) -> None:
    engine = init_db()
    with Session(engine) as session:
        trade = session.get(Trade, trade_id)
        if trade is None:
            return
        trade.status = status
        trade.pnl_pct = pnl_pct
        if status in (TradeStatus.STOPPED.value, TradeStatus.CLOSED.value,
                      TradeStatus.TARGET2.value):
            trade.closed_at = datetime.now(timezone.utc).isoformat()
        session.commit()


def daily_summary() -> dict:
    engine = init_db()
    today = datetime.now(timezone.utc).date().isoformat()
    with Session(engine) as session:
        rows = session.scalars(
            select(Trade).where(Trade.created_at.like(f"{today}%"))
        ).all()
        total = len(rows)
        wins = sum(1 for r in rows if r.pnl_pct > 0)
        losses = sum(1 for r in rows if r.pnl_pct < 0)
        net = round(sum(r.pnl_pct for r in rows), 2)
        win_rate = round(100 * wins / total, 1) if total else 0.0
        return {
            "date": today,
            "total": total,
            "wins": wins,
            "losses": losses,
            "open": sum(1 for r in rows if r.status == TradeStatus.OPEN.value),
            "net_pct": net,
            "win_rate": win_rate,
        }
