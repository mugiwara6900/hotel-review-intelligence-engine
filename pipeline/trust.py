"""
Per-review Trust Score in [0,1].

Exploits the data design: ~1/3 of reviews carry boilerplate, and the star rating
is only ~0.37 correlated with the text sentiment. A trustworthy review is one whose
star rating AGREES with its own aspect sentiment, is not mostly boilerplate, and is
verified. Trust is used to down-weight noisy reviews when aggregating the cube.

Recency is kept SEPARATE (it is a freshness weight, not a reliability signal); the
aggregation weight used by the cube is trust * recency.
"""
import math
from datetime import date


def star_to_unit(rating: int) -> float:
    """1..5 star -> [-1,1]."""
    return (rating - 3) / 2.0


def review_trust(rating: int, text_sentiment, n_boiler: int, n_total: int,
                 verified: bool) -> dict:
    """
    text_sentiment: mean aspect polarity in [-1,1], or None if no aspect signal.
    Returns dict with trust and its components (for transparency in the UI).
    """
    boiler_ratio = (n_boiler / n_total) if n_total else 1.0

    if text_sentiment is None:
        agreement = 0.4          # no substantive content -> mildly untrustworthy
        has_signal = 0.0
    else:
        # both in [-1,1]; |diff| in [0,2]; agreement in [0,1]
        agreement = 1.0 - abs(text_sentiment - star_to_unit(rating)) / 2.0
        has_signal = 1.0

    verified_bonus = 1.0 if verified else 0.4

    trust = (0.50 * agreement
             + 0.20 * (1.0 - boiler_ratio)
             + 0.15 * verified_bonus
             + 0.15 * has_signal)
    trust = max(0.0, min(1.0, trust))
    return {
        "trust": round(trust, 4),
        "agreement": round(agreement, 4),
        "boiler_ratio": round(boiler_ratio, 4),
        "verified": verified,
    }


def recency_weight(review_date: str, ref: date, half_life_months: float = 12.0) -> float:
    """Exponential freshness decay; 1.0 at ref, halves every `half_life_months`."""
    y, m, d = map(int, review_date.split("-"))
    months_ago = (ref.year - y) * 12 + (ref.month - m)
    months_ago = max(0, months_ago)
    return 0.5 ** (months_ago / half_life_months)
