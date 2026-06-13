"""Risk management: position sizing, RR validation, risk-level classification."""

from __future__ import annotations

from app.config import get_settings
from app.models import RiskLevel


def position_size(entry: float, stop_loss: float, *, capital: float | None = None,
                  risk_pct: float | None = None) -> int:
    """Quantity such that (entry - sl) * qty <= capital * risk_pct."""
    s = get_settings()
    capital = capital if capital is not None else s.capital
    risk_pct = risk_pct if risk_pct is not None else s.max_risk_per_trade
    risk_per_unit = abs(entry - stop_loss)
    if risk_per_unit <= 0:
        return 0
    max_loss = capital * risk_pct
    return max(0, int(max_loss // risk_per_unit))


def risk_reward(entry: float, stop_loss: float, target: float) -> float:
    risk = abs(entry - stop_loss)
    reward = abs(target - entry)
    return round(reward / risk, 2) if risk else 0.0


def classify_risk(rr: float, confidence: int) -> RiskLevel:
    if rr >= 3 and confidence >= 80:
        return RiskLevel.LOW
    if rr >= 2 and confidence >= 70:
        return RiskLevel.MEDIUM
    return RiskLevel.HIGH


def passes_rr(entry: float, stop_loss: float, target: float) -> bool:
    return risk_reward(entry, stop_loss, target) >= get_settings().min_risk_reward
