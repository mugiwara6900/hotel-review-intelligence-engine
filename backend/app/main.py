"""
Hotel Review Intelligence Engine — API.

Serves the precomputed cube + recommender; no heavy compute per request (the
embedding model loads once, lazily, only if a free-text query needs it).
"""
import os, sys
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# make the engine package + this app dir importable regardless of launch cwd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # backend/app
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
from store import get_store            # noqa: E402
from recommender import recommend, schema_output  # noqa: E402
from aspects import ASPECTS, CITIES    # noqa: E402
from personas import build_persona_tree  # noqa: E402
from llm import summarize              # noqa: E402

app = FastAPI(title="Hotel Review Intelligence Engine")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])

STORE = None


@app.on_event("startup")
def _load():
    global STORE
    STORE = get_store()
    print(f"loaded {len(STORE.hotels)} hotels, {len(STORE.profiles)} profiles")


class RecReq(BaseModel):
    profile_id: Optional[str] = None
    query: Optional[str] = None
    city: Optional[str] = None
    top_k: int = 5


class SummReq(BaseModel):
    recommendation: dict
    profile_description: Optional[str] = None


@app.get("/api/health")
def health():
    return {"ok": True, "hotels": len(STORE.hotels), "aspects": list(ASPECTS)}


@app.get("/api/meta")
def meta():
    import json
    ev = {}
    p = os.path.join(ROOT, "data", "artifacts", "eval.json")
    if os.path.exists(p):
        ev = json.load(open(p))
    return {"aspects": ASPECTS, "cities": CITIES, "meta": STORE.meta, "eval": ev}


@app.get("/api/profiles")
def profiles():
    return [{"profile_id": pid, "description": d} for pid, d in STORE.profiles.items()]


@app.get("/api/personas")
def personas():
    """Cascading persona tree: archetype -> variants (with distinguisher)."""
    return build_persona_tree(STORE.profiles)


@app.get("/api/cities")
def cities():
    out = []
    for c in sorted(STORE.by_city):
        out.append({"city": c, "n_hotels": len(STORE.by_city[c])})
    return out


@app.get("/api/hotels")
def hotels(city: Optional[str] = None):
    hs = STORE.hotels if not city else [STORE.by_id[h] for h in STORE.by_city.get(city, [])]
    return [{"hotel_id": h["hotel_id"], "hotel_name": h["hotel_name"], "city": h["city"],
             "category": h["category"], "n_reviews": h["n_reviews"],
             "star_avg": h["star_avg"], "experience_score": h["experience_score"],
             "rating_reality_gap": h["rating_reality_gap"]} for h in hs]


@app.get("/api/hotel/{hotel_id}")
def hotel(hotel_id: str):
    h = STORE.by_id.get(hotel_id)
    if not h:
        raise HTTPException(404, "hotel not found")
    return {**h,
            "aspect_labels": ASPECTS,
            "timeseries": STORE.hotel_timeseries(hotel_id),
            "evidence": STORE.evidence.get(hotel_id, {})}


@app.post("/api/recommend")
def api_recommend(req: RecReq):
    return recommend(STORE, profile_id=req.profile_id, query=req.query,
                     city=req.city, top_k=req.top_k)


@app.get("/api/schema/{profile_id}")
def api_schema(profile_id: str):
    """Recommendation in the toolkit's sample-schema shape (for validation)."""
    if profile_id not in STORE.profiles:
        raise HTTPException(404, "profile not found")
    return schema_output(STORE, profile_id)


@app.post("/api/summarize")
def api_summarize(req: SummReq):
    return summarize(req.recommendation, req.profile_description)
