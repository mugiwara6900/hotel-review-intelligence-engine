"""
Offline build: raw reviews -> analytical artifacts.

Produces (in data/artifacts/):
  hotels.json            per-hotel metadata + aspect scorecard + rating-vs-reality + trends
  cube.parquet           long (hotel, aspect, month) trust-weighted sentiment
  hotel_aspect.parquet   per (hotel, aspect) score, counts, polarization, trend
  reviews_enriched.parquet  per-review text sentiment, trust (for evaluation)
  evidence.json          per (hotel, aspect, polarity) top-trust example clauses
  meta.json              build metadata

Run:  .venv/bin/python pipeline/build.py
"""
import os, sys, json
from collections import defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

from aspects import ASPECTS, ASPECT_IDS
from absa import tag_review
from trust import review_trust, recency_weight, star_to_unit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "hotel_reviews.json")
ART = os.path.join(ROOT, "data", "artifacts")
REF = date(2026, 1, 1)               # recency reference (dataset ends 2025-12)
os.makedirs(ART, exist_ok=True)


def unit_to_five(u: float) -> float:
    """[-1,1] -> [1,5]."""
    return (u + 1) / 2 * 4 + 1


def main():
    reviews = json.load(open(RAW))
    print(f"loaded {len(reviews)} reviews")

    # accumulators
    clause_rows = []          # (hotel, aspect, month, polarity, weight, trust, recency)
    review_rows = []          # enriched per-review
    hotel_meta = {}
    # evidence: hotel -> aspect -> pol -> list of (trust, text, date, rating)
    evidence = defaultdict(lambda: defaultdict(lambda: {"pos": [], "neg": []}))

    for r in reviews:
        hid = r["hotel_id"]
        if hid not in hotel_meta:
            name = r["hotel_name"]
            city = name.rsplit(",", 1)[1].strip() if "," in name else "?"
            hotel_meta[hid] = {"hotel_id": hid, "hotel_name": name, "city": city,
                               "category": r["hotel_category"], "ratings": []}
        hotel_meta[hid]["ratings"].append(r["rating"])

        tagged = tag_review(r["review_text"])
        aspects = tagged["aspects"]
        text_sent = (sum(aspects.values()) / len(aspects)) if aspects else None
        tr = review_trust(r["rating"], text_sent, tagged["n_boiler"],
                          tagged["n_total"], r["verified"])
        rec = recency_weight(r["review_date"], REF)
        weight = tr["trust"] * rec
        month = r["review_date"][:7]

        review_rows.append({
            "review_id": r["review_id"], "hotel_id": hid, "rating": r["rating"],
            "date": r["review_date"], "verified": r["verified"],
            "text_sentiment": text_sent, "trust": tr["trust"],
            "agreement": tr["agreement"], "n_aspect": tagged["n_aspect"],
            "n_boiler": tagged["n_boiler"],
        })

        for cl in tagged["clauses"]:
            if cl["aspect"] is None:
                continue
            asp, pol = cl["aspect"], cl["polarity"]
            clause_rows.append({"hotel_id": hid, "aspect": asp, "month": month,
                                "polarity": pol, "weight": weight})
            bucket = "pos" if pol > 0 else "neg"
            evidence[hid][asp][bucket].append(
                (tr["trust"], cl["text"], r["review_date"], r["rating"]))

    clauses = pd.DataFrame(clause_rows)
    rev_df = pd.DataFrame(review_rows)
    print(f"tagged {len(clauses)} aspect-clauses across {clauses['hotel_id'].nunique()} hotels")

    # ---- cube: (hotel, aspect, month) weighted sentiment --------------------
    def wmean(g):
        w = g["weight"].to_numpy()
        p = g["polarity"].to_numpy()
        return (w * p).sum() / w.sum() if w.sum() else np.nan
    cube = (clauses.groupby(["hotel_id", "aspect", "month"])
            .apply(lambda g: pd.Series({"w_sentiment": wmean(g),
                                        "weight": g["weight"].sum(),
                                        "n": len(g)}), include_groups=False)
            .reset_index())
    cube.to_parquet(os.path.join(ART, "cube.parquet"))

    # ---- per (hotel, aspect): overall score, counts, polarization, trend ----
    ha_rows = []
    for (hid, asp), g in clauses.groupby(["hotel_id", "aspect"]):
        w = g["weight"].to_numpy(); p = g["polarity"].to_numpy()
        score = (w * p).sum() / w.sum() if w.sum() else np.nan
        pos = int((p > 0).sum()); neg = int((p < 0).sum()); n = len(p)
        polarization = min(pos, neg) / n if n else 0.0
        # temporal trend on QUARTERLY series (monthly buckets are too sparse
        # ~14 reviews/hotel/month spread over 14 aspects -> noisy; quarters are
        # ~3x denser and give robust, non-spiky trend tests)
        sub = cube[(cube.hotel_id == hid) & (cube.aspect == asp)].copy()
        sub["q"] = sub["month"].map(lambda m: (int(m[:4]) - 2024) * 4 + (int(m[5:7]) - 1) // 3)
        gq = (sub.groupby("q").apply(
                lambda x: pd.Series({"s": (x["w_sentiment"] * x["weight"]).sum() / x["weight"].sum(),
                                     "n": x["n"].sum()}), include_groups=False)
              .reset_index())
        gq = gq[gq["n"] >= 8].sort_values("q")
        trend_dir, trend_conf, slope = "stable", 0.0, 0.0
        if len(gq) >= 6:
            tau, pval = kendalltau(gq["q"], gq["s"])
            slope = float(np.polyfit(gq["q"], gq["s"], 1)[0])
            if pval is not None and pval < 0.05 and abs(slope) > 0.01:
                trend_dir = "improving" if tau > 0 else "declining"
                trend_conf = float(1 - pval)
        ha_rows.append({"hotel_id": hid, "aspect": asp, "score": score, "n": n,
                        "pos": pos, "neg": neg, "polarization": polarization,
                        "trend_dir": trend_dir, "trend_conf": round(trend_conf, 3),
                        "slope": round(slope, 5)})
    ha = pd.DataFrame(ha_rows)
    ha.to_parquet(os.path.join(ART, "hotel_aspect.parquet"))

    # ---- hotel-level rollups + rating-vs-reality ----------------------------
    hotels_out = []
    for hid, meta in hotel_meta.items():
        ratings = meta["ratings"]
        star_avg = float(np.mean(ratings))
        sub = clauses[clauses.hotel_id == hid]
        w = sub["weight"].to_numpy(); p = sub["polarity"].to_numpy()
        overall = float((w * p).sum() / w.sum()) if w.sum() else 0.0
        experience5 = unit_to_five(overall)
        gap = star_avg - experience5           # + => rated above experience (overrated)
        hasp = ha[ha.hotel_id == hid]
        # aspect scorecard
        scorecard = {row.aspect: {"score": round(float(row.score), 3), "n": int(row.n),
                                  "pos": int(row.pos), "neg": int(row.neg),
                                  "polarization": round(float(row.polarization), 3),
                                  "trend_dir": row.trend_dir,
                                  "trend_conf": float(row.trend_conf)}
                     for row in hasp.itertuples()}
        # gap driver = worst-scoring aspect with enough evidence
        gap_driver = None
        elig = hasp[hasp.n >= 20].sort_values("score")
        if len(elig):
            gap_driver = elig.iloc[0].aspect
        # notable trends
        trends = [{"aspect": row.aspect, "dir": row.trend_dir, "conf": float(row.trend_conf)}
                  for row in hasp.itertuples()
                  if row.trend_dir != "stable"]
        hotels_out.append({
            "hotel_id": hid, "hotel_name": meta["hotel_name"], "city": meta["city"],
            "category": meta["category"], "n_reviews": len(ratings),
            "star_avg": round(star_avg, 3),
            "experience_score": round(experience5, 3),
            "rating_reality_gap": round(gap, 3),
            "gap_driver": gap_driver,
            "overall_sentiment": round(overall, 3),
            "scorecard": scorecard,
            "trends": sorted(trends, key=lambda t: -t["conf"]),
        })

    json.dump(hotels_out, open(os.path.join(ART, "hotels.json"), "w"), indent=1)
    rev_df.to_parquet(os.path.join(ART, "reviews_enriched.parquet"))

    # ---- evidence: keep top-6 highest-trust clauses per (hotel, aspect, pol) -
    ev_out = {}
    for hid, asps in evidence.items():
        ev_out[hid] = {}
        for asp, buckets in asps.items():
            ev_out[hid][asp] = {}
            for pol, items in buckets.items():
                items.sort(key=lambda x: -x[0])
                # dedup by clause text, keep highest trust
                seen, keep = set(), []
                for tr_, text, dt, rating in items:
                    if text.lower() in seen:
                        continue
                    seen.add(text.lower())
                    keep.append({"text": text, "date": dt, "rating": rating,
                                 "trust": round(tr_, 3)})
                    if len(keep) >= 6:
                        break
                ev_out[hid][asp][pol] = keep
    json.dump(ev_out, open(os.path.join(ART, "evidence.json"), "w"), indent=1)

    meta = {"n_reviews": len(reviews), "n_hotels": len(hotel_meta),
            "n_aspect_clauses": int(len(clauses)),
            "aspects": ASPECTS, "ref_date": REF.isoformat(),
            "months": sorted(clauses["month"].unique().tolist())}
    json.dump(meta, open(os.path.join(ART, "meta.json"), "w"), indent=1)
    print("artifacts written to", ART)
    print(f"  hotels={len(hotels_out)}  cube_rows={len(cube)}  ha_rows={len(ha)}")
    # quick sanity: rating-vs-reality spread
    gaps = [h["rating_reality_gap"] for h in hotels_out]
    print(f"  rating-reality gap: min={min(gaps):.2f} max={max(gaps):.2f} "
          f"mean={np.mean(gaps):.2f}")


if __name__ == "__main__":
    main()
