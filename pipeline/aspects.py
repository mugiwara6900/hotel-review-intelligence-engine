"""
Aspect taxonomy + reverse-engineered review-template map.

The review corpus is fully templated: only 105 distinct sentence fragments across
all 50k reviews. 12 are generic openers/closers whose star-rating distribution is
identical to the global average (avg ~3.65) => pure noise, stripped. The other 93
map cleanly to (aspect, polarity). We therefore get deterministic, 100%-coverage,
fully explainable aspect-based sentiment on this dataset, with an embedding fallback
(see absa.py) for any out-of-vocabulary phrasing.

This module has no heavy dependencies so it can be imported anywhere.
"""

# ---- 14 aspects (canonical id -> display label) -----------------------------
ASPECTS = {
    "cleanliness":   "Cleanliness",
    "service":       "Service & staff",
    "location":      "Location & centrality",
    "culture":       "Local culture & authenticity",
    "value":         "Value for money",
    "wellness":      "Spa & wellness",
    "food":          "Food & dining",
    "quiet":         "Quiet & restful",
    "wifi":          "WiFi & work",
    "accessibility": "Accessibility",
    "family":        "Family friendliness",
    "safety":        "Safety",
    "beach":         "Beach access",
    "nightlife":     "Nightlife & social",
}

# quiet vs nightlife are opposing desires; personalization weights resolve this.
OPPOSING = [("quiet", "nightlife")]

# ---- Generic openers/closers = noise, stripped before ABSA ------------------
BOILERPLATE = {
    # openers
    "second time staying at this property",
    "stayed here for a few nights",
    "stopped here on a longer trip",
    "we had high hopes for this stay",
    "booked this for a short trip",
    "chose this hotel based on the reviews",
    # closers (sentiment-shaped words but randomly attached => no signal)
    "decent for one night, not for longer",
    "would book again without hesitation",
    "mixed feelings overall but mostly positive",
    "overall a solid choice",
    "would consider returning",
    "not sure i'd come back",
}

# ---- 93 substantive templates -> (aspect, polarity) -------------------------
# polarity: +1 positive, -1 negative
TEMPLATE_MAP = {
    # service (incl. luxury / refinement)
    "the level of refinement and personal service was world-class": ("service", +1),
    "impeccable five-star service, every tiny detail considered": ("service", +1),
    "pure luxury from check-in to checkout": ("service", +1),
    "utterly indulgent": ("service", +1),
    "front desk was friendly and incredibly helpful with every request": ("service", +1),
    "the team remembered our names and anticipated everything we needed": ("service", +1),
    "staff went above and beyond": ("service", +1),
    "genuinely warm, attentive service throughout": ("service", +1),
    "service was indifferent and slow throughout the stay": ("service", -1),
    "front desk was rude and unhelpful whenever we asked for anything": ("service", -1),
    "called itself five-star but the service felt distinctly mid-range": ("service", -1),
    "didn't live up to its luxury billing at all": ("service", -1),
    # wellness / spa / pool
    "the spa was a highlight": ("wellness", +1),
    "incredible massages and a serene relaxation pool": ("wellness", +1),
    "wonderful wellness facilities; the sauna and treatments left us completely refreshed": ("wellness", +1),
    "a proper retreat: yoga in the morning and an excellent spa in the afternoon": ("wellness", +1),
    "wellness facilities were tired and the pool was often closed": ("wellness", -1),
    "the spa was small and underwhelming for a property of this class": ("wellness", -1),
    # nightlife / social
    "great bars and clubs right around the corner, perfect for a night out": ("nightlife", +1),
    "buzzing area after dark with plenty of lively spots within walking distance": ("nightlife", +1),
    "the rooftop bar was packed and fun, and the nightlife nearby was excellent": ("nightlife", +1),
    "don't come here for nightlife": ("nightlife", -1),
    "everything shuts early and it's sleepy": ("nightlife", -1),
    "dead quiet at night with nothing to do in the area": ("nightlife", -1),
    # local culture / authenticity
    "loved that it sat in a genuine local neighborhood, not a tourist bubble": ("culture", +1),
    "great base for experiencing the real culture": ("culture", +1),
    "artisans and street food all around": ("culture", +1),
    "steps away from authentic local markets and family-run eateries": ("culture", +1),
    "felt like a generic tourist zone with no local character at all": ("culture", -1),
    "very touristy strip; hard to find anything authentic or local nearby": ("culture", -1),
    # wifi / work / business
    "the business center and conference facilities were excellent, ideal for work trips": ("wifi", +1),
    "great setup for business travel: fast reliable internet and a proper desk": ("wifi", +1),
    "meeting rooms were well-equipped and the wifi was rock solid for video calls": ("wifi", +1),
    "no proper workspace and the internet was far too slow for business": ("wifi", -1),
    "wifi kept dropping during calls, which was frustrating for work": ("wifi", -1),
    # value / price
    "excellent value for the price": ("value", +1),
    "far better than i expected for the rate": ("value", +1),
    "affordable and comfortable, a smart choice for a tighter budget": ("value", +1),
    "great bang for your buck; you really get a lot for what you pay": ("value", +1),
    "overpriced for what you actually get": ("value", -1),
    "far too expensive for such an average, no-frills experience": ("value", -1),
    # cleanliness
    "spotlessly clean room and an immaculate bathroom": ("cleanliness", +1),
    "everything was sparkling clean, clearly very well maintained": ("cleanliness", +1),
    "housekeeping was impeccable; the room was fresh every single day": ("cleanliness", +1),
    "room wasn't clean on arrival": ("cleanliness", -1),
    "found hair in the bathroom": ("cleanliness", -1),
    "housekeeping was inconsistent and the carpets looked grubby": ("cleanliness", -1),
    # accessibility
    "fully step-free with a spacious, well-designed accessible room": ("accessibility", +1),
    "getting around was easy with my wheelchair; ramps and lifts everywhere": ("accessibility", +1),
    "excellent accessibility": ("accessibility", +1),
    "wide doorways, roll-in shower, and helpful staff": ("accessibility", +1),
    "not accessible": ("accessibility", -1),
    "no ramps and the lift didn't reach all floors": ("accessibility", -1),
    "step-heavy layout made it very difficult with reduced mobility": ("accessibility", -1),
    # location / centrality
    "you can't beat the location": ("location", +1),
    "everything was a short stroll away": ("location", +1),
    "right in the heart of the city, so easy to get everywhere on foot": ("location", +1),
    "perfect central location, walking distance to all the main sights": ("location", +1),
    "the location was far from everything and required long, expensive taxi rides": ("location", -1),
    "felt quite isolated": ("location", -1),
    "nothing within walking distance": ("location", -1),
    # beach
    "just steps from a beautiful stretch of beach with loungers ready": ("beach", +1),
    "direct beach access made the whole stay feel like a proper getaway": ("beach", +1),
    "woke up to the sea every morning": ("beach", +1),
    "the beachfront setting was perfect": ("beach", +1),
    "the beach was a 20-minute drive away, not 'on the beach' as advertised": ("beach", -1),
    "no real beach access": ("beach", -1),
    "just a rocky shore you couldn't use": ("beach", -1),
    # quiet / noise
    "soundproofing was superb, not a peep from the street": ("quiet", +1),
    "very quiet despite being central": ("quiet", +1),
    "slept beautifully": ("quiet", +1),
    "room was wonderfully peaceful and the blackout curtains were perfect": ("quiet", +1),
    "room was noisy due to nearby construction and thin walls": ("quiet", -1),
    "constant street noise made it hard to sleep": ("quiet", -1),
    # food / dining
    "on-site restaurant was a highlight": ("food", +1),
    "beautifully prepared local dishes": ("food", +1),
    "the breakfast spread was extensive and genuinely delicious": ("food", +1),
    "outstanding dining; we never felt the need to eat elsewhere": ("food", +1),
    "the restaurant was disappointing and the menu was very limited": ("food", -1),
    "breakfast was overpriced at $45 and surprisingly basic": ("food", -1),
    # family / kids
    "the kids loved the pool and the staff were wonderful with our toddler": ("family", +1),
    "plenty for children to do and the family suite had loads of space": ("family", +1),
    "fantastic for families": ("family", +1),
    "connecting rooms, a kids' club, and high chairs at breakfast": ("family", +1),
    "cramped rooms and nothing for the little ones to do": ("family", -1),
    "not great for kids": ("family", -1),
    "no facilities and the staff seemed annoyed by children": ("family", -1),
    # safety
    "quiet, safe neighborhood": ("safety", +1),
    "i never once felt uncomfortable coming back late": ("safety", +1),
    "as a solo traveler i felt very secure here, both in the hotel and the surrounding streets": ("safety", +1),
    "felt completely safe walking back alone at night; the area is well-lit and security was attentive": ("safety", +1),
    "the neighborhood felt sketchy after dark and i didn't feel safe coming back alone": ("safety", -1),
    "poorly lit surroundings made me uneasy walking back at night": ("safety", -1),
}

# ---- Aspect prototype phrases (embedding fallback + query->aspect matching) --
# Short natural phrases per aspect; used to embed the aspect concept.
ASPECT_PROTOTYPES = {
    "cleanliness":   ["clean room", "spotless immaculate bathroom", "housekeeping and hygiene", "dirty or grubby room"],
    "service":       ["helpful attentive staff", "front desk service", "five-star personal service", "rude unhelpful staff"],
    "location":      ["central location", "walkable to sights", "close to everything", "far and isolated"],
    "culture":       ["authentic local neighbourhood", "local markets and street food", "real local culture", "touristy generic zone"],
    "value":         ["good value for money", "affordable price", "worth the rate", "overpriced expensive"],
    "wellness":      ["spa and wellness", "massage sauna pool", "relaxation retreat", "wellness facilities"],
    "food":          ["restaurant and dining", "delicious breakfast", "on-site food", "great local dishes"],
    "quiet":         ["quiet peaceful room", "good soundproofing", "restful sleep", "noisy street"],
    "wifi":          ["fast reliable wifi", "workspace and desk", "business and meeting facilities", "internet for work calls"],
    "accessibility": ["step-free wheelchair access", "ramps and lifts", "accessible room", "mobility friendly"],
    "family":        ["family friendly", "kids club and pool", "connecting rooms for children", "facilities for toddlers"],
    "safety":        ["safe neighbourhood", "feel secure walking at night", "well-lit and secure area", "personal safety"],
    "beach":         ["beach access", "beachfront by the sea", "steps to the beach", "seaside"],
    "nightlife":     ["nightlife and bars", "lively social scene", "clubs and rooftop bars", "night out nearby"],
}

# ---- Profile persona parsing: phrase -> (aspect, weight) --------------------
# Matched (case-insensitive substring) against a profile description to build an
# aspect-priority vector. Travel-logistics phrases are DISTRACTORS -> ignored.
PROFILE_ASPECT_CUES = {
    "cleanliness":   ["clean", "spotless", "spotlessly", "hygien", "immaculate"],
    "service":       ["attentive", "personal service", "five-star", "impeccable", "refinement",
                       "privacy", "helpful", "luxury", "high-end", "discerning", "world-class"],
    "location":      ["central", "walkable", "walking", "heart of", "office district", "minimize travel",
                       "central location", "central, walkable"],
    "culture":       ["local culture", "markets", "authentic", "local dining", "real culture", "artisan"],
    "value":         ["budget", "value", "affordable", "cheap", "tight budget", "shoestring",
                       "splitting costs", "good value", "value is everything", "expense-account"],
    "wellness":      ["spa", "wellness", "massage", "sauna", "retreat", "unwind", "self-care", "yoga"],
    "food":          ["food", "dining", "restaurant", "culinary", "foodie", "cuisine", "wine", "eat"],
    "quiet":         ["quiet", "peaceful", "restful", "calls", "focus", "soundproof"],
    "wifi":          ["wifi", "wi-fi", "internet", "remote work", "reliable wifi", "meeting space",
                       "conference", "workspace", "video call"],
    "accessibility": ["step-free", "wheelchair", "mobility", "accessib", "reduced mobility", "ramps"],
    "family":        ["family", "kids", "children", "toddler", "connecting rooms", "kids' club", "pool"],
    "safety":        ["safe", "safety", "secure", "safety-conscious"],
    "beach":         ["beach", "seaside", "sea view", "beachfront", "sun-seeker", "beach access"],
    "nightlife":     ["nightlife", "bars", "clubs", "social scene", "party", "night out", "lively"],
}

# Distractor phrases that appear in profiles but NEVER in reviews -> ignore.
PROFILE_DISTRACTORS = [
    "direct flight", "multi-city", "premium-cabin", "layover", "flights", "routing",
]

# Budget cue -> soft hotel-category preference. Checked in this order (most
# specific first) so a "mid-range" persona never trips a budget cue.
BUDGET_CUES = {
    "5-star": ["luxury", "five-star", "high-end", "budget is no object", "no object",
               "world-class", "premium", "discerning", "refinement", "impeccable five-star"],
    "3-star": ["shoestring", "backpacker", "tight budget", "value is everything",
               "cheaply", "on a budget", "tighter budget"],
    "4-star": ["mid-range", "mid-to-high", "upper budget", "higher budget",
               "expense-account", "mid-range to upper", "for experiences"],
}
BUDGET_ORDER = ["5-star", "3-star", "4-star"]

# Hard-constraint cues in a free-text query (gate, not just weight)
HARD_CONSTRAINT_CUES = {
    "accessibility": ["step-free", "wheelchair", "accessible", "mobility"],
    "family":        ["with kids", "with children", "toddler", "family room", "connecting room"],
    "beach":         ["on the beach", "beachfront", "beach access"],
}

CITIES = [
    "Amsterdam", "Bali", "Bangkok", "Barcelona", "Cape Town", "Dubai",
    "Istanbul", "Lima", "Lisbon", "London", "Mexico City", "Mumbai",
    "New York", "Paris", "Rome", "San Francisco", "Seoul", "Singapore",
    "Sydney", "Tokyo",
]

ASPECT_IDS = list(ASPECTS.keys())
