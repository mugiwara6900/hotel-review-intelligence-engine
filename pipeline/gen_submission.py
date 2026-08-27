"""
Generate the toolkit-schema recommendation output for all 50 profiles.

Writes data/artifacts/recommendations.json (list of per-profile objects in the
sample schema: profile_id, archetype, desired_dims, top_hotels[]).

Run:  .venv/bin/python pipeline/gen_submission.py
"""
import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from store import get_store
from recommender import schema_output

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "artifacts", "recommendations.json")


def main():
    store = get_store()
    out = [schema_output(store, pid) for pid in store.profiles]
    json.dump(out, open(OUT, "w"), indent=2)
    print(f"wrote {len(out)} profiles -> {OUT}\n")
    print("sample (P01):")
    print(json.dumps(out[0], indent=2))


if __name__ == "__main__":
    main()
