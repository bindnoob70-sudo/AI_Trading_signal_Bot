"""Option-chain analytics: PCR, max pain, OI buildup, ATM IV, suggested strike."""

from __future__ import annotations

from dataclasses import dataclass

from app.models import OptionChain, OptionLeg


@dataclass
class OptionAnalytics:
    spot: float
    atm_strike: float
    pcr: float                 # put-call ratio by OI
    max_pain: float
    atm_iv_ce: float
    atm_iv_pe: float
    ce_oi_change: float        # total CE OI change near ATM
    pe_oi_change: float        # total PE OI change near ATM
    bias: str                  # "Bullish" | "Bearish" | "Neutral"
    suggested_strike: float
    suggested_side: str        # "CE" | "PE"


def _atm_strike(chain: OptionChain) -> float:
    strikes = sorted({leg.strike for leg in chain.legs})
    return min(strikes, key=lambda k: abs(k - chain.spot))


def put_call_ratio(chain: OptionChain) -> float:
    ce_oi = sum(l.oi for l in chain.legs if l.option_type == "CE")
    pe_oi = sum(l.oi for l in chain.legs if l.option_type == "PE")
    return round(pe_oi / ce_oi, 2) if ce_oi else 0.0


def max_pain(chain: OptionChain) -> float:
    """Strike at which total option-writer payout is minimised."""
    strikes = sorted({l.strike for l in chain.legs})
    ce = {l.strike: l.oi for l in chain.legs if l.option_type == "CE"}
    pe = {l.strike: l.oi for l in chain.legs if l.option_type == "PE"}
    best_strike, best_pain = strikes[0], float("inf")
    for expiry_price in strikes:
        pain = 0.0
        for k in strikes:
            pain += ce.get(k, 0.0) * max(0.0, expiry_price - k)  # CE writers' loss
            pain += pe.get(k, 0.0) * max(0.0, k - expiry_price)  # PE writers' loss
        if pain < best_pain:
            best_pain, best_strike = pain, expiry_price
    return best_strike


def analyze(chain: OptionChain) -> OptionAnalytics:
    atm = _atm_strike(chain)
    pcr = put_call_ratio(chain)
    mp = max_pain(chain)

    def near(leg: OptionLeg) -> bool:
        return abs(leg.strike - atm) <= (atm * 0.01)

    ce_oi_chg = sum(l.oi_change for l in chain.legs if l.option_type == "CE" and near(l))
    pe_oi_chg = sum(l.oi_change for l in chain.legs if l.option_type == "PE" and near(l))
    atm_ce = next((l for l in chain.legs if l.option_type == "CE" and l.strike == atm), None)
    atm_pe = next((l for l in chain.legs if l.option_type == "PE" and l.strike == atm), None)

    # Bullish if puts are being written (PE OI rising) and PCR high; vice versa.
    if pe_oi_chg > ce_oi_chg and pcr >= 1.0:
        bias, side = "Bullish", "CE"
    elif ce_oi_chg > pe_oi_chg and pcr < 1.0:
        bias, side = "Bearish", "PE"
    else:
        bias, side = "Neutral", "CE" if chain.spot >= mp else "PE"

    return OptionAnalytics(
        spot=chain.spot,
        atm_strike=atm,
        pcr=pcr,
        max_pain=mp,
        atm_iv_ce=atm_ce.iv if atm_ce else 0.0,
        atm_iv_pe=atm_pe.iv if atm_pe else 0.0,
        ce_oi_change=round(ce_oi_chg),
        pe_oi_change=round(pe_oi_chg),
        bias=bias,
        suggested_strike=atm,
        suggested_side=side,
    )
