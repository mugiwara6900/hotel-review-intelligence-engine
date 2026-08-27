"""In-memory artifact store, shared by the recommender and the API."""
import os, json, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aspects import ASPECT_PROTOTYPES, ASPECT_IDS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "data", "artifacts")


class Store:
    def __init__(self):
        self.hotels = json.load(open(os.path.join(ART, "hotels.json")))
        self.by_id = {h["hotel_id"]: h for h in self.hotels}
        self.evidence = json.load(open(os.path.join(ART, "evidence.json")))
        self.meta = json.load(open(os.path.join(ART, "meta.json")))
        self.by_city = {}
        for h in self.hotels:
            self.by_city.setdefault(h["city"], []).append(h["hotel_id"])
        self.profiles = {}
        pf = os.path.join(ROOT, "data", "raw", "user_profiles.json")
        if os.path.exists(pf):
            for p in json.load(open(pf)):
                self.profiles[p["profile_id"]] = p["description"]
        # lazy embedding assets
        self._model = None
        self._proto_vecs = None
        self._proto_aspects = None
        self._cube = None

    # ---- monthly drift series (lazy) ---------------------------------------
    def cube(self):
        if self._cube is None:
            import pandas as pd
            self._cube = pd.read_parquet(os.path.join(ART, "cube.parquet"))
        return self._cube

    def hotel_timeseries(self, hotel_id: str) -> dict:
        """Quarterly series (matches the quarterly trend test) for smooth display."""
        import pandas as pd
        c = self.cube()
        sub = c[c.hotel_id == hotel_id].copy()
        sub["q"] = sub["month"].map(lambda m: f"{m[2:4]}Q{(int(m[5:7]) - 1) // 3 + 1}")
        out = {}
        for asp, g in sub.groupby("aspect"):
            gq = (g.groupby("q").apply(
                    lambda x: pd.Series({"s": (x["w_sentiment"] * x["weight"]).sum() / x["weight"].sum(),
                                         "n": int(x["n"].sum())}), include_groups=False)
                  .reset_index().sort_values("q"))
            out[asp] = [{"month": r.q, "sentiment": round(float(r.s), 3), "n": int(r.n)}
                        for r in gq.itertuples()]
        return out

    # ---- embeddings (lazy) --------------------------------------------------
    def embedder(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                import numpy as np
                self._model = SentenceTransformer("all-MiniLM-L6-v2")
                protos, aspects = [], []
                for aid, phrases in ASPECT_PROTOTYPES.items():
                    for p in phrases:
                        protos.append(p); aspects.append(aid)
                self._proto_vecs = np.asarray(
                    self._model.encode(protos, normalize_embeddings=True))
                self._proto_aspects = aspects
            except Exception as e:  # graceful: keyword-only mode
                print("embedder unavailable, keyword-only intent:", e)
                self._model = False
        return self._model

    def query_aspect_sims(self, text: str):
        """Return {aspect: max cosine sim} for a free-text query, or {} if no model."""
        m = self.embedder()
        if not m:
            return {}
        import numpy as np
        v = m.encode([text], normalize_embeddings=True)[0]
        sims = self._proto_vecs @ v
        out = {}
        for a, s in zip(self._proto_aspects, sims):
            out[a] = max(out.get(a, -1), float(s))
        return out


_STORE = None
def get_store() -> "Store":
    global _STORE
    if _STORE is None:
        _STORE = Store()
    return _STORE
