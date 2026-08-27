# Hotel Review Intelligence Engine

An AI system that turns ~50,000 noisy hotel reviews into **evidence-based**, trustworthy
intelligence — for two audiences from **one shared core**:

- **Traveller lens** — personalised, city-scoped **top-5 recommendations** from a user
  profile + free-text semantic intent, where *every pick is justified by quoted review
  evidence*, a trust gauge, and honest caveats.
- **Hotel-intelligence lens** — per-hotel performance over time, aspect scorecards,
  statistically-validated temporal drift, rating-vs-reality gaps, and contradiction
  analysis for operators / marketplace analysts.

Built for Expedia Group's Innovation Round (Problem Statement 2).

---

## Why this design — what the data is really testing

We profiled the dataset before modelling and found it is deliberately engineered with traps
that break the naive *"average the stars + run sentiment + cosine-match the profile"* approach:

| Finding (measured) | Consequence for the design |
|---|---|
| Star rating ↔ **crude** sentiment corr = **0.48** | Looks like "ratings are noise" — the trap. |
| The whole corpus is **only 105 sentence templates**; 12 are generic openers/closers (avg rating ≈ 3.65 → random noise), appearing in **~1 in 3** reviews | Strip boilerplate first; reverse-engineer the 93 substantive templates → **deterministic, 100%-coverage, explainable ABSA**. |
| After boilerplate-stripped ABSA, sentiment ↔ rating corr = **0.80** | The ratings are actually meaningful; the naive pipeline was measuring the boilerplate. |
| Residual rating-vs-experience gap spans **−0.23 … +0.44★** per hotel | A genuine, per-hotel over/under-rating signal (with an identifiable driver aspect). |
| Profiles contain **distractors** ("direct flights", "multi-city") that never appear in reviews | Parse profiles into hotel-relevant aspect priorities; **discard travel-logistics noise**. |
| `verified` flag does **not** predict reliability here (agreement 0.865 vs 0.863) | We down-weight it only lightly and say so. |
| **No calendar seasonality** (global monthly rating flat ~3.65; only 1/14 aspects trips a *strict* gate, with incoherent shape) | Report **per-hotel temporal drift** (Mann-Kendall, significance-gated) — we do **not** fabricate seasons. |
| Each hotel covers only **4–7 aspects** (a characteristic profile) | Recommender matches priorities to aspects a hotel *actually* has evidence for; flags "no evidence" honestly. |

**Headline results** (`data/artifacts/eval.json`):
- Boilerplate-stripped ABSA correlates **0.80** with ratings vs **0.48** crude (**1.65×**); boilerplate alone costs 0.066.
- Personalisation lift: top-5 score **+0.335** higher on each profile's priority aspects than the city average — **positive for 100% of the 50 profiles**.
- Seasonality gate: **1/14** aspects (borderline, incoherent) → temporal drift, not seasons.

---

## Architecture — one Aspect × Time × Trust cube, four reads

```
raw 50k reviews
   │  clean → strip 12 boilerplate templates → sentence-split
   │  → map 93 templates to (aspect, polarity)   [deterministic ABSA, embedding fallback]
   │  → per-review Trust Score → trust×recency weight → link evidence
   ▼
CUBE  (hotel × aspect × month)  = trust-weighted sentiment + evidence pointers
   ├─ Trust Score      … the weight used to WRITE the cube
   ├─ Rating-vs-Reality… star signal vs measured-experience signal (a READ)
   ├─ Temporal drift   … the time axis, Mann-Kendall significance-gated (quarterly)
   └─ Recommendation   … retrieval over the cube for a profile + intent
        Traveller lens ─────────────┘        └───────────── Operator lens
```

The heavy transform runs **offline** and writes artifacts; the API serves reads with no
per-request modelling (the embedding model loads once, lazily, only for free-text queries).

**14 aspects:** cleanliness · service · location · local-culture · value · wellness · food ·
quiet · wifi/work · accessibility · family · safety · beach · nightlife.

---

## Tech stack

- **Engine / pipeline:** Python, pandas, NumPy, SciPy, scikit-learn, `sentence-transformers`
  (all-MiniLM-L6-v2, for open-vocabulary intent + OOV fallback only).
- **Backend:** FastAPI + Uvicorn, serving precomputed Parquet/JSON artifacts.
- **LLM (optional):** a local open-source model via **Ollama** for evidence-grounded
  natural-language summaries; deterministic template fallback so the demo never depends on it.
- **Frontend:** React + Vite + Recharts.

---

## Setup & run

Prereqs: Python 3.11+, Node 18+, (optional) [Ollama](https://ollama.com) for LLM summaries.

```bash
# 0) place the toolkit data
#    data/raw/hotel_reviews.json  and  data/raw/user_profiles.json

# 1) Python engine
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 2) build all analytical artifacts (~5s)
.venv/bin/python pipeline/build.py
.venv/bin/python pipeline/evaluate.py        # optional: metrics + seasonality gate

# 3) API  (port 8020 to match the frontend; set HIE_LLM=1 to enable Ollama summaries)
HIE_LLM=0 .venv/bin/uvicorn --app-dir backend app.main:app --port 8020

# 4) Web UI (new terminal)
cd frontend && npm install && npm run dev
```

Open the printed Vite URL. LLM summaries: install Ollama, `ollama pull qwen3-coder:30b`
(or set `HIE_LLM_MODEL` to any local model), and run the API with `HIE_LLM=1`.

`make setup && make build && make api` / `make web` shortcuts are in the `Makefile`.

---

## API

| Endpoint | Purpose |
|---|---|
| `POST /api/recommend` `{profile_id?, query?, city?, top_k?}` | Top-5 with evidence, trust, trend, caveats |
| `GET /api/hotel/{id}` | Scorecard, quarterly drift series, rating-vs-reality, evidence |
| `GET /api/hotels?city=` · `GET /api/cities` · `GET /api/profiles` | Lookups |
| `POST /api/summarize` | Evidence-grounded LLM/template summary of a recommendation |
| `GET /api/meta` | Aspects, cities, eval metrics |

Example:
```bash
curl -s localhost:8020/api/recommend -H 'Content-Type: application/json' \
  -d '{"profile_id":"P02","query":"quiet room with great wifi in Tokyo"}'
```

---

## Project structure

```
pipeline/     aspects.py (taxonomy + 105-template map) · absa.py · trust.py
              build.py (→ artifacts) · evaluate.py · store.py · intent.py · recommender.py
backend/app/  main.py (FastAPI) · llm.py (Ollama + fallback)
frontend/     Vite React app — Traveller + Operator views
data/raw/     input JSON        data/artifacts/  generated cube, scorecards, evidence, eval
notebooks/    (EDA lives in evaluate.py; artifacts double as EDA evidence)
```

See `ASSUMPTIONS.md`, `LIMITATIONS.md`, and `SOLUTION_SUMMARY.md`.
