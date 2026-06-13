"""Smoke + unit tests that run fully offline using the paper provider."""

from __future__ import annotations

from app.data.providers.paper import PaperProvider
from app.indicators import options as opt
from app.indicators.technical import indicator_snapshot
from app.strategy import risk_manager as rm
from app.strategy import signal_engine


def test_paper_candles():
    p = PaperProvider(seed=1)
    candles = p.get_candles("NIFTY", limit=120)
    assert len(candles) == 120
    assert all(c.high >= c.low for c in candles)


def test_indicator_snapshot_keys():
    p = PaperProvider(seed=2)
    snap = indicator_snapshot(p.get_candles("BANKNIFTY", limit=120))
    for key in ("close", "ema9", "rsi", "macd", "vwap", "atr", "volume", "volume_avg"):
        assert key in snap
    assert 0 <= snap["rsi"] <= 100


def test_option_analytics():
    p = PaperProvider(seed=3)
    chain = p.get_option_chain("NIFTY")
    oa = opt.analyze(chain)
    assert oa.pcr >= 0
    assert oa.atm_strike > 0
    assert oa.suggested_side in ("CE", "PE")


def test_risk_manager():
    assert rm.risk_reward(100, 95, 110) == 2.0
    assert rm.position_size(100, 95, capital=100_000, risk_pct=0.01) == 200
    assert rm.passes_rr(100, 95, 110) is True


def test_signal_scan_runs():
    p = PaperProvider(seed=7)
    signals = signal_engine.scan(p, symbols=["NIFTY", "BANKNIFTY"])
    for sig in signals:
        assert sig.risk_reward >= 2.0
        assert sig.confidence >= 70
        assert sig.entry > 0
