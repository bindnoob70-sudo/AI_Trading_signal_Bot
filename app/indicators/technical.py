"""Pure technical indicators built on pandas/numpy.

All functions take a list[Candle] and return either a pandas Series or a scalar
(the most-recent value). Kept dependency-light so the bot runs anywhere.
"""

from __future__ import annotations

import pandas as pd

from app.models import Candle


def to_frame(candles: list[Candle]) -> pd.DataFrame:
    df = pd.DataFrame(
        {
            "ts": [c.ts for c in candles],
            "open": [c.open for c in candles],
            "high": [c.high for c in candles],
            "low": [c.low for c in candles],
            "close": [c.close for c in candles],
            "volume": [c.volume for c in candles],
        }
    )
    return df


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, 1e-9)
    return 100 - (100 / (1 + rs))


def macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    macd_line = ema(series, fast) - ema(series, slow)
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return macd_line, signal_line, hist


def vwap(df: pd.DataFrame) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3.0
    cum_vol = df["volume"].cumsum().replace(0.0, 1e-9)
    return (typical * df["volume"]).cumsum() / cum_vol


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False).mean()


def last(series: pd.Series) -> float:
    return float(series.iloc[-1])


def indicator_snapshot(candles: list[Candle]) -> dict[str, float]:
    """Compute the latest value of every indicator we care about."""
    df = to_frame(candles)
    close = df["close"]
    macd_line, signal_line, hist = macd(close)
    vol_avg = df["volume"].rolling(20).mean()
    return {
        "close": last(close),
        "ema9": last(ema(close, 9)),
        "ema21": last(ema(close, 21)),
        "ema50": last(ema(close, 50)),
        "rsi": last(rsi(close)),
        "macd": last(macd_line),
        "macd_signal": last(signal_line),
        "macd_hist": last(hist),
        "vwap": last(vwap(df)),
        "atr": last(atr(df)),
        "volume": last(df["volume"]),
        "volume_avg": float(vol_avg.iloc[-1]) if not pd.isna(vol_avg.iloc[-1]) else last(df["volume"]),
    }
