"""
Group the 50 provided personas into human-readable archetypes for a cascading
selector: Archetype -> Variant. The 50 profiles are really ~12 archetypes x ~4
variants (variants differ mostly by clause order and by travel-logistics
distractors, which our engine ignores anyway).

archetype()          -> canonical archetype name for a description
build_persona_tree() -> [{archetype, variants:[{profile_id, description, distinguisher}]}]
The `distinguisher` is the clauses unique to a variant within its archetype
(distractors removed) so the second dropdown shows only what actually differs.
"""
from aspects import PROFILE_DISTRACTORS

# ordered (name, keywords) — first match wins; order resolves overlaps
ARCHETYPE_RULES = [
    ("Accessibility-focused traveller", ["step-free", "wheelchair", "mobility", "accessib"]),
    ("Family with children",            ["toddler", "children", "kids", "connecting rooms",
                                         "family-friendly", "family with", "family of", "parents"]),
    ("Budget backpacker",               ["backpacker", "shoestring", "tight budget", "value is everything"]),
    ("Luxury / high-end guest",         ["luxury", "five-star", "world-class", "budget is no object",
                                         "no object", "refinement", "high-end", "discerning"]),
    ("Wellness / self-care retreat",    ["self-care", "wellness retreat", "retreat"]),
    ("Romantic / honeymoon couple",     ["honeymoon", "romantic"]),
    ("Culinary / foodie traveller",     ["foodie", "culinary", "food-and-wine", "restaurant scene",
                                         "great food"]),
    ("Beach / sun seeker",              ["beach", "sun-seeker"]),
    ("Corporate / business traveller",  ["corporate", "road-warrior", "business travel",
                                         "office district", "expense-account", "meeting space",
                                         "frequent business"]),
    ("Long-stay remote worker",         ["freelancer", "remote worker", "remote work",
                                         "digital nomad", "long-stay", "long stay", "extended stay"]),
    ("Friends group / city break",      ["friends", "group", "bachelor", "bachelorette",
                                         "city break", "splitting costs"]),
    ("Solo culture explorer",           ["solo", "traveling alone", "safety-conscious"]),
]


def archetype(description: str) -> str:
    t = description.lower()
    for name, kws in ARCHETYPE_RULES:
        if any(k in t for k in kws):
            return name
    return "Other"


def _clauses(desc: str):
    return [c.strip() for c in desc.split(",") if c.strip()]


def _is_distractor(clause: str) -> bool:
    c = clause.lower()
    return any(d in c for d in PROFILE_DISTRACTORS)


def build_persona_tree(profiles: dict) -> list:
    """profiles: {profile_id: description} -> archetype tree."""
    from collections import defaultdict
    groups = defaultdict(list)
    for pid, desc in profiles.items():
        groups[archetype(desc)].append((pid, desc))

    tree = []
    for name in [n for n, _ in ARCHETYPE_RULES] + ["Other"]:
        members = sorted(groups.get(name, []))
        if not members:
            continue
        # a clause is "common" if a majority of variants mention it (handles
        # reordered/near-duplicate phrasings) -> distinguisher = only what differs
        from collections import Counter
        cnt = Counter(c for _, d in members for c in set(_clauses(d)))
        thresh = max(2, (len(members) + 1) // 2)
        common = {c for c, n in cnt.items() if n >= thresh}
        variants = []
        for pid, desc in members:
            uniq = [c for c in _clauses(desc)
                    if c not in common and not _is_distractor(c)]
            distinguisher = "; ".join(uniq) if uniq else "core preferences"
            variants.append({"profile_id": pid, "description": desc,
                             "distinguisher": distinguisher})
        tree.append({"archetype": name, "n": len(variants), "variants": variants})
    return tree


if __name__ == "__main__":
    import os, sys, json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    profs = {p["profile_id"]: p["description"]
             for p in json.load(open(os.path.join(ROOT, "data/raw/user_profiles.json")))}
    tree = build_persona_tree(profs)
    total = 0
    for g in tree:
        total += g["n"]
        print(f"\n{g['archetype']}  ({g['n']})")
        for v in g["variants"]:
            print(f"   {v['profile_id']}: {v['distinguisher']}")
    print(f"\nTOTAL personas covered: {total} in {len(tree)} archetypes")
