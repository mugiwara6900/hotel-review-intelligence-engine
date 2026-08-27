"""
Intent parsing: profile persona + free-text query -> structured aspect-priority
vector, hard constraints, city, and budget/category preference.

Travel-logistics phrases (direct flights, multi-city, ...) are DISTRACTORS that
appear in profiles but never in reviews -> explicitly ignored.
"""
import re
from aspects import (PROFILE_ASPECT_CUES, PROFILE_DISTRACTORS, BUDGET_CUES,
                     BUDGET_ORDER, HARD_CONSTRAINT_CUES, CITIES, ASPECT_IDS)

# words that intensify a stated preference
_EMPHATIC = ("everything", "essential", "must", "rock-solid", "world-class",
             "impeccable", "requires", "require", "need", "keen", "loves", "love",
             "expects", "no object", "spotless", "full ", "always")


def _strip_distractors(text: str) -> str:
    t = text.lower()
    for d in PROFILE_DISTRACTORS:
        t = t.replace(d, " ")
    return t


def parse_profile(description: str) -> dict:
    """Return {aspect: weight>0} from a persona description."""
    t = _strip_distractors(description)
    weights = {}
    for aspect, cues in PROFILE_ASPECT_CUES.items():
        hits = 0
        emph = 0
        for cue in cues:
            if cue in t:
                hits += 1
                # emphatic if an intensifier sits near the cue
                idx = t.find(cue)
                window = t[max(0, idx - 20): idx + len(cue) + 20]
                if any(e in window for e in _EMPHATIC):
                    emph += 1
        if hits:
            weights[aspect] = 1.0 + 0.5 * (hits - 1) + 0.75 * emph
    return weights


def infer_category(text: str) -> str | None:
    t = text.lower()
    for cat in BUDGET_ORDER:                 # 5-star, then 3-star, then 4-star
        if any(c in t for c in BUDGET_CUES[cat]):
            return cat
    return None


def detect_city(text: str) -> str | None:
    t = text.lower()
    for c in CITIES:
        if c.lower() in t:
            return c
    return None


def parse_query(query: str, store=None) -> dict:
    """Return {aspect_boosts, hard_constraints, city, category}."""
    q = (query or "").strip()
    boosts, hard = {}, []
    # keyword cues (reuse profile cues)
    tl = _strip_distractors(q)
    for aspect, cues in PROFILE_ASPECT_CUES.items():
        if any(cue in tl for cue in cues):
            boosts[aspect] = boosts.get(aspect, 0) + 1.5
    # semantic boosts via embeddings (open-vocabulary intent)
    if store is not None and q:
        for aspect, sim in store.query_aspect_sims(q).items():
            if sim >= 0.45:
                boosts[aspect] = boosts.get(aspect, 0) + 1.5 * (sim - 0.4)
    # hard constraints
    for aspect, cues in HARD_CONSTRAINT_CUES.items():
        if any(c in tl for c in cues):
            hard.append(aspect)
    return {"aspect_boosts": boosts, "hard_constraints": hard,
            "city": detect_city(q), "category": infer_category(q)}


def build_priority(profile_desc: str | None, query: str | None, store=None) -> dict:
    """
    Augment model: profile sets the base aspect-priority vector; the query
    boosts/adds aspects and contributes hard filters + city/budget overrides.
    """
    base = parse_profile(profile_desc) if profile_desc else {}
    qp = parse_query(query, store) if query else {
        "aspect_boosts": {}, "hard_constraints": [], "city": None, "category": None}
    priority = dict(base)
    for a, w in qp["aspect_boosts"].items():
        priority[a] = priority.get(a, 0) + w
    category = qp["category"] or (infer_category(profile_desc) if profile_desc else None)
    city = qp["city"]
    # normalize priority to sum 1 (keep empty -> empty)
    tot = sum(priority.values())
    norm = {a: w / tot for a, w in priority.items()} if tot else {}
    return {
        "priority": norm,
        "priority_raw": priority,
        "hard_constraints": qp["hard_constraints"],
        "city": city,
        "category": category,
    }
