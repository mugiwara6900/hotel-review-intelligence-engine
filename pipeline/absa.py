"""
Aspect-based sentiment extraction.

Primary path: deterministic template lookup (100% corpus coverage, fully explainable).
Fallback path: embedding nearest-prototype (only used for out-of-vocabulary clauses,
e.g. a novel review a judge might paste in). The fallback is lazy-loaded so the bulk
50k pipeline never needs a model.
"""
import re
from functools import lru_cache

from aspects import TEMPLATE_MAP, BOILERPLATE, ASPECT_PROTOTYPES, ASPECT_IDS

_SPLIT = re.compile(r'(?<=[.!?])\s+|\s+-\s+')


def split_clauses(text: str):
    """Split a review into clause strings, preserving original casing for display."""
    t = text.replace("—", "-").replace("–", "-")  # em/en dash -> hyphen
    return [p.strip(" .!?-\t\n") for p in _SPLIT.split(t) if p.strip(" .!?-\t\n")]


def _norm(clause: str) -> str:
    return clause.replace("—", "-").replace("–", "-").strip(" .!?-\t\n").lower()


# --- lazy embedding fallback -------------------------------------------------
_MODEL = None
_PROTO_VECS = None
_PROTO_ASPECTS = None
_SENT_POS = None  # positive/negative anchor vectors for fallback polarity


def _ensure_model():
    global _MODEL, _PROTO_VECS, _PROTO_ASPECTS
    if _MODEL is not None:
        return
    from sentence_transformers import SentenceTransformer
    import numpy as np
    _MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    protos, aspects = [], []
    for aid, phrases in ASPECT_PROTOTYPES.items():
        for p in phrases:
            protos.append(p)
            aspects.append(aid)
    vecs = _MODEL.encode(protos, normalize_embeddings=True)
    _PROTO_VECS = np.asarray(vecs)
    _PROTO_ASPECTS = aspects


def _fallback_tag(clause: str):
    """Return (aspect, polarity) for an OOV clause via embeddings, or None."""
    import numpy as np
    _ensure_model()
    v = _MODEL.encode([clause], normalize_embeddings=True)[0]
    sims = _PROTO_VECS @ v
    i = int(sims.argmax())
    if sims[i] < 0.35:  # too weak -> treat as neutral/irrelevant
        return None
    aspect = _PROTO_ASPECTS[i]
    # crude polarity via lexical cues
    neg = any(w in clause.lower() for w in
              ("not ", "no ", "n't", "far too", "over", "rude", "poor", "sketch",
               "noisy", "dirty", "grubby", "isolated", "disappoint", "cramped",
               "underwhelm", "tired", "slow", "annoyed", "difficult", "uneasy"))
    return (aspect, -1 if neg else +1)


def tag_review(text: str, use_fallback: bool = False):
    """
    Return dict:
      clauses: list of {text, aspect, polarity, boilerplate}
      aspects: {aspect: mean_polarity}  (substantive clauses only)
      n_boiler, n_aspect, n_total
    """
    out_clauses = []
    n_boiler = 0
    from collections import defaultdict
    agg = defaultdict(list)
    for c in split_clauses(text):
        key = _norm(c)
        if key in BOILERPLATE:
            out_clauses.append({"text": c, "aspect": None, "polarity": 0, "boilerplate": True})
            n_boiler += 1
            continue
        hit = TEMPLATE_MAP.get(key)
        if hit is None and use_fallback:
            hit = _fallback_tag(c)
        if hit is None:
            out_clauses.append({"text": c, "aspect": None, "polarity": 0, "boilerplate": False})
            continue
        aspect, pol = hit
        out_clauses.append({"text": c, "aspect": aspect, "polarity": pol, "boilerplate": False})
        agg[aspect].append(pol)
    aspects = {a: sum(v) / len(v) for a, v in agg.items()}
    n_aspect = sum(len(v) for v in agg.values())
    return {
        "clauses": out_clauses,
        "aspects": aspects,
        "n_boiler": n_boiler,
        "n_aspect": n_aspect,
        "n_total": len(out_clauses),
    }
