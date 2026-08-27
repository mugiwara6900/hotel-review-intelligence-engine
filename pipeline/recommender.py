"""
City-scoped, evidence-based recommender over the precomputed cube.

score(hotel) = weighted alignment of the intent priority vector to the hotel's
aspect strengths (each discounted by evidence volume), blended with a soft
category/budget match. Hard constraints (e.g. step-free) act as gates.
Every recommendation carries quoted evidence, trust context, and trend caveats.
"""
import re
from aspects import ASPECTS
from intent import build_priority, parse_profile

_CAT_ORDER = {"3-star": 0, "4-star": 1, "5-star": 2}

# our aspect ids -> the dimension names used in the toolkit's sample schema
DIM_NAME = {
    "safety": "safety", "culture": "local_culture", "location": "location_central",
    "cleanliness": "cleanliness", "service": "service", "value": "value",
    "wellness": "spa_wellness", "food": "food_dining", "quiet": "quiet_room",
    "wifi": "wifi_business", "accessibility": "step_free_access",
    "family": "family_friendly", "beach": "beach_access", "nightlife": "nightlife",
}


def _aspect_fit(hotel: dict, aspect: str):
    """Return (fit in [0,1], score[-1,1] or None, n). Unknown aspect -> discounted."""
    sc = hotel["scorecard"].get(aspect)
    if sc is None:
        return 0.35, None, 0          # present-in-priority but no evidence -> penalized
    s, n = sc["score"], sc["n"]
    conf = n / (n + 15)               # evidence-volume confidence
    fit = ((s + 1) / 2) * (0.55 + 0.45 * conf)
    return fit, s, n


def _category_fit(hotel_cat: str, pref: str | None) -> float:
    if not pref:
        return 0.6
    d = abs(_CAT_ORDER[hotel_cat] - _CAT_ORDER[pref])
    return {0: 1.0, 1: 0.6, 2: 0.15}[d]


def _passes_hard(hotel: dict, hard: list) -> bool:
    for a in hard:
        sc = hotel["scorecard"].get(a)
        if sc is None or sc["score"] <= 0 or sc["n"] < 5:
            return False
    return True


def recommend(store, profile_id=None, query=None, city=None, top_k=5) -> dict:
    profile_desc = store.profiles.get(profile_id) if profile_id else None
    parsed = build_priority(profile_desc, query, store)
    priority = parsed["priority"]
    resolved_city = city or parsed["city"]
    category = parsed["category"]
    hard = parsed["hard_constraints"]

    # candidate set (city-scoped when known)
    if resolved_city and resolved_city in store.by_city:
        cand = [store.by_id[h] for h in store.by_city[resolved_city]]
    else:
        cand = list(store.hotels)

    scored = []
    for h in cand:
        if not _passes_hard(h, hard):
            continue
        if priority:
            asp_score = sum(w * _aspect_fit(h, a)[0] for a, w in priority.items())
        else:  # no stated priorities -> overall experience
            asp_score = (h["overall_sentiment"] + 1) / 2
        cat_score = _category_fit(h["category"], category)
        final = 0.80 * asp_score + 0.20 * cat_score
        scored.append((final, asp_score, h))

    scored.sort(key=lambda x: -x[0])
    recs = [_format(store, h, priority, final, category)
            for rank, (final, _asp, h) in enumerate(scored[:top_k], 1)]
    for i, r in enumerate(recs, 1):
        r["rank"] = i
    return {
        "query": query, "profile_id": profile_id,
        "profile_description": profile_desc,
        "resolved_city": resolved_city, "category_pref": category,
        "priority": priority, "hard_constraints": hard,
        "n_candidates": len(scored), "recommendations": recs,
    }


def _format(store, hotel: dict, priority: dict, match_score: float,
            category: str | None) -> dict:
    hid = hotel["hotel_id"]
    ev = store.evidence.get(hid, {})
    # rank the priority aspects this hotel actually satisfies well
    ranked = []
    for a, w in sorted(priority.items(), key=lambda kv: -kv[1]):
        fit, s, n = _aspect_fit(hotel, a)
        if s is not None and s > 0.1:
            ranked.append((a, w, s, n))
    why = []
    for a, w, s, n in ranked[:3]:
        snippets = [{"snippet": e["text"], "date": e["date"], "rating": e["rating"]}
                    for e in (ev.get(a, {}).get("pos", []) or [])[:2]]
        why.append({"aspect": a, "aspect_label": ASPECTS[a],
                    "hotel_sentiment": round(s, 3), "reviews_considered": n,
                    "evidence": snippets})

    # caveats: declining trends (esp. on priority aspects) + rating-vs-reality
    caveats = []
    for t in hotel.get("trends", []):
        if t["dir"] == "declining":
            note = f"{ASPECTS.get(t['aspect'], t['aspect'])} sentiment is declining"
            if t["aspect"] in priority:
                note += " (an aspect you care about)"
            caveats.append(f"{note} — {int(t['conf']*100)}% confidence")
    gap = hotel["rating_reality_gap"]
    if gap > 0.15:
        drv = hotel.get("gap_driver")
        caveats.append(f"Star rating sits ~{gap:.2f}★ above measured experience"
                       + (f", driven by {ASPECTS.get(drv, drv)}" if drv else ""))
    # transparency: flag a strongly-desired aspect we have no evidence on
    if priority:
        top_aspect = max(priority, key=priority.get)
        if priority[top_aspect] >= 0.25 and top_aspect not in hotel["scorecard"]:
            caveats.append(f"No review evidence on {ASPECTS[top_aspect]} for this hotel")

    trend = [{"aspect": t["aspect"], "aspect_label": ASPECTS.get(t["aspect"], t["aspect"]),
              "direction": t["dir"], "confidence": t["conf"]}
             for t in hotel.get("trends", []) if t["aspect"] in priority]

    return {
        "hotel_id": hid, "hotel_name": hotel["hotel_name"], "city": hotel["city"],
        "category": hotel["category"], "match_score": round(match_score, 3),
        "why": why,
        "trust": {"trust_weighted_rating": hotel["experience_score"],
                  "star_rating": hotel["star_avg"],
                  "rating_reality_gap": gap},
        "trend": trend,
        "caveats": caveats,
    }


def schema_output(store, profile_id, top_k=5) -> dict:
    """
    Emit a recommendation in the toolkit's sample-schema shape:
      {profile_id, archetype, desired_dims, top_hotels:[{rank, hotel_id,
       hotel_name, hotel_category, score}]}
    Profile-driven and global (no city / free-text), matching the sample where
    P01's picks span multiple cities. `score` is our fit on a 0-5 scale.
    """
    from personas import archetype as archetype_of
    desc = store.profiles.get(profile_id, "")
    arch = re.sub(r"[^a-z0-9]+", "_", archetype_of(desc).lower()).strip("_")
    prio = parse_profile(desc)  # the aspects this profile actually desires
    desired_dims = [DIM_NAME.get(a, a) for a, _ in sorted(prio.items(), key=lambda kv: -kv[1])]
    res = recommend(store, profile_id=profile_id, top_k=top_k)  # global, profile-only
    top_hotels = [{
        "rank": r["rank"], "hotel_id": r["hotel_id"], "hotel_name": r["hotel_name"],
        "hotel_category": r["category"], "score": round(r["match_score"] * 5, 3),
    } for r in res["recommendations"]]
    return {"profile_id": profile_id, "archetype": arch,
            "desired_dims": desired_dims, "top_hotels": top_hotels}
