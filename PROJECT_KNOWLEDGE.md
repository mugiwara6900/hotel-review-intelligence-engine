# Hotel Review Intelligence Engine — Complete Project Knowledge Base

> Purpose of this document: a single, self-contained source describing the entire project —
> problem, data, method, architecture, results, design, and deliverables — written so it can be
> uploaded to NotebookLM (or any LLM tool) and used to answer questions, generate a slide deck,
> an audio overview, a briefing, an FAQ, or a study guide. Every statement is intended to stand
> on its own. All numbers are real, produced by the project's own pipeline and evaluation.

---

## 1. Executive summary

The Hotel Review Intelligence Engine is an AI system that turns approximately 50,000 noisy,
contradictory hotel reviews into evidence-based, personalized hotel recommendations and
operator-facing intelligence. It was built for the Expedia Group hackathon Innovation Round,
Problem Statement 2 (an individual entry).

The system is built on one precomputed data structure — an "Aspect × Time × Trust cube" — that
powers two lenses over the same evidence: a traveller-facing recommender (personalized top-5
hotels, each justified by quoted reviews and traceable arithmetic) and a hotel-intelligence
dashboard (performance over time, aspect scorecards, statistically-validated sentiment drift,
rating-versus-reality gaps, and reviewer-contradiction analysis).

The central idea is trust through transparency: no score, recommendation, or trend appears
without the specific review sentences and the math behind it. A large language model is used only
to phrase natural-language summaries from that evidence; it never decides the ranking.

The engine's headline results: naive sentiment correlates only 0.48 with the star rating (making
ratings look like noise), but the project's boilerplate-stripped aspect analysis recovers a 0.80
correlation — a 1.65× improvement. Personalization lifts each traveller's top-5 by +0.335 on the
aspects they care about, positive for 100% of all 50 profiles. And when validated against the
toolkit's reference output schema, the engine independently reproduces 4 of the 5 reference hotels
for profile P01 (3 at the exact rank) with an identical set of desired dimensions.

---

## 2. The challenge and the problem statement

Event: Expedia Group hackathon, Innovation Round, Problem Statement 2 ("Hotel Review Intelligence
Engine"). Participation is individual (teams not allowed). The round is followed by a Demo Round
and a Finale Live Round.

Official problem statement: "Build an AI-powered hotel intelligence system that analyzes hotel
reviews and ratings to assess hotel performance over time, detect seasonal and aspect-level
sentiment shifts, and generate personalized, evidence-based hotel recommendations based on user
profile, review context, and semantic intent."

Capabilities the brief lists as examples: hotel performance tracking over time; aspect-based
reasoning across themes (cleanliness, service, amenities, value, location); detection of seasonal
or temporal sentiment drift; personalized recommendations from a user profile; contradiction
handling across different reviewers; semantic search / retrieval / RAG-based flows.

What strong solutions demonstrate (per the brief): intelligent processing of structured and
unstructured review data; temporal reasoning and trend detection; profile-aware recommendation
logic; semantic retrieval and evidence-based summarization; strong backend/pipeline design; and
actionable outputs instead of generic summaries.

The required output (per the toolkit FAQ): the model should return the top 5 recommendations,
ranked by relevance, and each recommendation should follow a defined output schema (a sample was
later provided; see Section 11).

### The user and business problem being addressed

Travellers cannot trust star averages. Reviews are noisy, contradictory, and full of filler; the
highest-rated hotel is often not the best one for a particular person. Hotel operators and a
marketplace like Expedia need early, trustworthy signals about which aspects of which hotels are
declining, beneath a flat star average. Both problems require reading the review text, per aspect,
over time — not the star rating.

---

## 3. The datasets (inputs)

Only the two files provided in the toolkit are used; no external data (per the event rules).

hotel_reviews.json — approximately 50,000 review records. Each record has: review_id, hotel_id,
hotel_name (formatted "Name, City"), hotel_category (3-star, 4-star, or 5-star), rating (integer
1 to 5), review_date (YYYY-MM-DD), review_text (short, 37 to 339 characters), and verified
(boolean). The data covers 120 hotels across 20 cities, spanning 24 months from January 2024 to
December 2025. About 82% of reviews are verified.

The 20 cities: Amsterdam, Bali, Bangkok, Barcelona, Cape Town, Dubai, Istanbul, Lima, Lisbon,
London, Mexico City, Mumbai, New York, Paris, Rome, San Francisco, Seoul, Singapore, Sydney,
Tokyo. Hotels per city range from 2 (New York) to 13 (San Francisco).

user_profiles.json — approximately 50 user records. Each has a profile_id (P01 to P50) and a
natural-language description of the traveller's preferences (a persona). The 50 profiles cluster
into 12 archetypes, each with about 4 to 5 variants.

The 12 archetypes: Solo culture explorer; Corporate / business traveller; Family with children;
Romantic / honeymoon couple; Budget backpacker; Luxury / high-end guest; Culinary / foodie
traveller; Accessibility-focused traveller; Beach / sun seeker; Long-stay remote worker; Friends
group / city break; Wellness / self-care retreat.

---

## 4. The critical data findings (why the problem is hard)

The project profiled the data before modelling and found it is deliberately engineered with
traps that break the naive "average the stars, run sentiment, cosine-match the profile" approach.
These findings, not assumptions, drove every design decision.

Finding 1 — The star rating is not the truth. A crude bag-of-words sentiment read of the review
text correlates only 0.48 with the star rating (an earlier, cruder lexical pass showed as low as
0.37). This makes the ratings look like noise, which is the trap. You cannot rank hotels by
average stars.

Finding 2 — The corpus is a closed set of templates. Across all 50,000 reviews there are only 105
distinct sentence fragments. The top 100 templates cover about 98% of all fragments. This means an
almost-perfect, fully explainable aspect-and-sentiment extraction can be built by reverse-
engineering the generator's templates, rather than trusting a black-box sentiment model.

Finding 3 — About one in three reviews carries boilerplate filler. Twelve generic sentences (six
openers such as "second time staying at this property" and six closers such as "overall a solid
choice" or "not sure I'd come back") each appear roughly 3,300 to 4,200 times. Crucially, their
star-rating distributions are statistically identical and randomly attached — the phrase "not sure
I'd come back" sits on just as many 5-star reviews as 1-star. A naive sentiment model is fooled by
these. Stripping them is essential.

Finding 4 — After stripping boilerplate and doing true aspect-based sentiment analysis, the
correlation with the star rating jumps to 0.80. The ratings are actually meaningful; the naive
pipeline was measuring the boilerplate noise. Boilerplate inclusion alone costs about 0.07 of
correlation.

Finding 5 — Profiles contain deliberate distractors. Preferences like "direct flights",
"multi-city routing", and "premium-cabin flights" appear in the profiles but never appear in any
review (zero occurrences). Personalization must parse the profile into hotel-relevant aspect
priorities and discard travel-logistics noise.

Finding 6 — Reviews are multi-aspect with mixed sentiment inside a single review. One review can be
positive on luxury and accessibility while negative on cleanliness at the same time. This mandates
aspect-based sentiment analysis, not document-level sentiment, and is the concrete form of
"contradiction handling."

Finding 7 — The "verified" flag does not predict reliability in this dataset. Verified and
unverified reviews have nearly identical internal consistency (rating-text agreement 0.865 versus
0.863). So the project uses verified only as a light prior and documents that it is not
discriminative here.

Finding 8 — There is no meaningful seasonality in the text. There are zero seasonal keywords (no
"summer", "Christmas", "monsoon"), and the global monthly average rating is essentially flat at
about 3.65 across all 24 months. Under a strict statistical gate, only 1 of 14 aspects trips a
seasonality flag, and its monthly shape is incoherent noise. So the project reports genuine
per-hotel temporal drift over time, and explicitly does not fabricate seasons.

Finding 9 — Each hotel has a characteristic aspect profile. Hotels cover only 4 to 7 aspects each
(the aspects their reviews actually mention). Smaller and 5-star boutique hotels tend to score near
perfect on their aspects; large hotels are more moderate. The recommender must handle sparse aspect
coverage and flag "no evidence" honestly.

---

## 5. The 14 aspects and the aspect taxonomy

The system models 14 aspects, chosen because they appear in both the reviews and the profiles
(the shared vocabulary is the bridge for personalization):

cleanliness; service (and staff, including luxury/refinement); location (centrality and
walkability); local culture (authenticity versus touristy); value (for money); wellness (spa,
pool, sauna); food (dining, breakfast); quiet (noise, restfulness); wifi (and workspace, business
facilities); accessibility (step-free, wheelchair); family (kids, connecting rooms); safety; beach
(access); nightlife (bars, social scene).

Note that some aspects are opposing desires: "quiet" and "nightlife" pull against each other, and
the data encodes this (a phrase like "dead quiet at night with nothing to do" is negative for a
nightlife-seeker but implicitly positive for a quiet-seeker). Personalization weights resolve this.

---

## 6. Methodology — how the engine works, step by step

### 6.1 Preprocessing and boilerplate stripping
Each review is unicode-normalized and split into sentence-level clauses. The 12 known generic
openers and closers are detected and removed so that only substantive aspect clauses remain. This
is the single most important step, because it is what recovers the true signal (see Finding 4).

### 6.2 Aspect-based sentiment analysis (ABSA)
Primary path: a deterministic template map. All 93 substantive sentence templates were hand-mapped
to an (aspect, polarity) pair, giving 100% coverage on this corpus with perfect precision, and it
is fully explainable. Fallback path: for any out-of-vocabulary text (for example, a novel review a
judge might paste in), a sentence-transformer model (all-MiniLM-L6-v2) embeds the clause and
assigns the nearest aspect prototype, with a lexical polarity heuristic. The bulk 50k pipeline
never needs the model; the fallback exists for generalization.

### 6.3 Per-review Trust Score
Each review gets a Trust Score in the range 0 to 1, combining: (a) agreement between the star
rating and the clause-level sentiment, (b) low boilerplate density, (c) the verified flag (light
weight, since it is not discriminative here), and (d) whether the review has substantive aspect
content. Trust is used to down-weight noisy reviews when aggregating. Trust also serves as a
transparency signal in the operator view. On this clean, templated dataset the trust distribution
is compressed (about 0.56 to 1.0); its main value is exposing the boilerplate problem, not dramatic
re-ranking.

### 6.4 The Aspect × Time × Trust cube
For every combination of (hotel, aspect, month), the pipeline aggregates a trust-weighted (and
recency-weighted) sentiment value, plus counts and pointers to the specific evidence sentences. This
cube is the shared core; both product lenses are just different reads of it. The cube has about
15,221 rows (hotel × aspect × month) and about 681 hotel-aspect combinations; it is built from
about 113,526 substantive aspect-clauses (the remaining ~45,000 fragments were boilerplate that was
stripped). The full offline build runs in roughly 4 to 5 seconds.

### 6.5 Temporal drift detection
For each (hotel, aspect), the monthly series is aggregated into 8 quarters (monthly buckets are too
sparse, about 14 reviews per hotel per month spread over 14 aspects). A Mann-Kendall trend test is
run on the quarterly series; a trend is reported only when it is statistically significant
(p < 0.05) with a meaningful slope — otherwise the system says "stable / no significant change."
About 11 significant trends across 10 hotels survive this gate. Examples: Hotel Onyx, New York —
service declining at about 98% confidence; a Seoul hotel — family improving at 99% confidence; The
Meridian Riverside, Mumbai — safety and location declining.

### 6.6 Seasonality gate (an intellectual-honesty step)
Before claiming any seasonality, the pipeline tests whether aspect sentiment actually varies by
calendar month. Under a strict gate (p < 0.01 and a large spread), only 1 of 14 aspects flags, and
its shape is incoherent noise (for example, beach sentiment does not track a single hemisphere's
summer, which makes sense because the hotels span both hemispheres). Conclusion: no robust
seasonality; report temporal drift instead. This honesty is itself a differentiator.

### 6.7 Rating-versus-reality
Per hotel, the average star rating is compared with the measured experience (the trust-weighted
sentiment rescaled to a 1-to-5 scale). The gap identifies over-rated and under-rated hotels, and
names the aspect driving the biggest gap. Across the portfolio the gap ranges from about -0.23 to
+0.44 stars (mean about +0.06). Example: one Lima hotel is over-rated by +0.44 stars driven by
family; a Rome hotel is under-rated by about -0.23 stars.

### 6.8 Intent parsing (personalization)
A profile description is parsed into a structured aspect-priority vector using curated cue phrases,
while travel-logistics distractors are discarded. A free-text query is additionally parsed for: a
city (extracted if named), aspect emphasis/boosts (via keyword cues and sentence-transformer
similarity to aspect prototypes — this is the semantic-intent component), and hard constraints (for
example "step-free"). The query augments the profile (adds and boosts aspects) rather than
replacing it, and applies hard filters as gates. A soft budget-to-category preference is inferred
from wording (luxury to 5-star, backpacker to 3-star, mid-range to 4-star).

### 6.9 The recommender (ranking)
Within the resolved candidate set (a city if one is known, otherwise all 120 hotels globally), each
hotel is scored as a weighted alignment of the intent priority vector to the hotel's aspect
strengths, where each aspect's fit is discounted by how much evidence (review volume) supports it.
This is blended with a soft category/budget match (about 80% aspect fit, 20% category fit). Hard
constraints act as gates (a hotel must have positive evidence on a required aspect). The top 5 are
returned. For each, the system attaches the highest-trust supporting evidence sentences, a trust
read, the rating-versus-reality gap, any significant trends, and honest caveats (for example, "no
review evidence on WiFi for this hotel"). The exact match arithmetic is exposed in the interface as
"the math": each aspect's contribution is priority-weight times aspect-fit, summing (with budget
fit) to the match percentage.

### 6.10 Language model use (quarantined)
When enabled, a local open-source LLM (via Ollama) writes only the short natural-language summary
of a recommendation, fed strictly the structured evidence and told not to invent facts. A
deterministic template summary is the default so the demo is reproducible offline. The ranking
itself is deterministic arithmetic and never depends on the LLM.

---

## 7. Architecture and technology stack

Data flow: raw 50k reviews → clean and strip boilerplate → sentence-split → map to (aspect,
polarity) via the deterministic template map (embedding fallback) → per-review Trust Score →
trust × recency weighting → the Aspect × Time × Trust cube (persisted as artifacts) → two lenses:
the traveller recommender and the operator intelligence view. The heavy transform runs offline and
writes artifacts; the API serves reads with no heavy per-request compute (the embedding model loads
once, lazily, only for free-text queries).

Technology stack: Python 3.11 with pandas, NumPy, SciPy, and scikit-learn for the pipeline;
sentence-transformers (all-MiniLM-L6-v2) for open-vocabulary semantic intent and the ABSA fallback;
FastAPI plus Uvicorn for the backend, serving precomputed Parquet and JSON artifacts; React 18 with
Vite and Recharts for the frontend; the Fraunces and Inter fonts, self-hosted; and an optional local
open-source LLM via Ollama for evidence-grounded summaries (with a deterministic template fallback).

Backend API endpoints: POST /api/recommend (top-5 with evidence, trust, trends, caveats); GET
/api/hotel/{id} (scorecard, quarterly drift series, rating-vs-reality, evidence); GET /api/hotels,
/api/cities, /api/profiles, /api/personas (lookups); GET /api/meta (aspects, cities, eval metrics);
POST /api/summarize (LLM/template summary); GET /api/schema/{profile_id} (the toolkit-schema output
for validation).

Repository structure: pipeline/ holds the engine (aspects.py — taxonomy and the 105-template map;
absa.py; trust.py; build.py — builds the artifacts; evaluate.py — metrics and the seasonality gate;
store.py; intent.py; recommender.py; personas.py — the 12-archetype grouping; gen_submission.py —
generates the schema output for all 50 profiles). backend/app/ holds the FastAPI app and the LLM
wrapper. frontend/ holds the React app. data/raw/ holds the input JSON; data/artifacts/ holds the
generated cube, scorecards, evidence, eval metrics, and recommendations.json.

---

## 8. The two lenses (product features)

### 8.1 Traveller lens
The traveller experience is calm and editorial by default. The user picks a traveller archetype
(and a specific variant) and optionally types a free-text intent and a city. The engine returns a
ranked shortlist of five hotels as an editorial list (serif hotel names, a quiet match readout, a
one-line natural-language reason, and an inline rating-versus-reality indicator). Selecting a hotel
opens a centered detail modal showing: the match percentage, the rating-versus-reality gauge, the
"why it fits you" aspects each with a quoted review sentence, "the math" (the exact arithmetic of
the match), any significant trend, honest caveats, and an "explain this in words" LLM summary.
Additional features: clickable example prompts in the empty state; a compare mode that pins two or
three hotels and shows them side by side on the user's priority aspects (with the best hotel per
aspect highlighted and honest "no evidence" cells); keyboard navigation; and an animated count-up on
the match percentage.

### 8.2 Operator lens (hotel intelligence)
The operator view lets an analyst browse a city's hotels (each marked with a rating-versus-reality
dot). Hovering a hotel previews its intelligence; clicking pins it open. The detail shows KPI tiles
(average stars, measured experience, rating gap, aspects tracked), a rating-versus-reality gauge, an
aspect scorecard radar, a temporal drift chart (with a Mann-Kendall confidence note), and collapsible
sections for reviewer contradictions ("where reviewers disagree") and quoted evidence ("in their
words").

### 8.3 The methodology disclosure ("How this works")
A quiet link opens a panel presenting the engine's headline metrics in plain language (the
boilerplate-trap correlations, the personalization lift, and the seasonality verdict), plus a short
explanation that the ranking is traceable arithmetic and the LLM only phrases the summary. This
embodies the design principle "calm by default, intelligence on demand."

---

## 9. Design and user experience

Register: product (design serves the product). Platform: web. Personality: calm and editorial —
quiet confidence, content-first, generous whitespace, magazine-like restraint. Color strategy:
Restrained — a light "paper" background (#F4F6F3), near-black ink (#16211C), and a single deep pine
accent (#0E5B4C), with semantic green/amber/red reserved for data. No gradients, no glass, no glow.
Typography: a serif (Fraunces) for display and hotel names paired with a clean sans (Inter) for UI
and data — a deliberate serif-plus-sans contrast pairing. The interface deliberately avoids four
anti-references: generic SaaS analytics dashboards, framework-default styling, neon "AI/crypto"
clichés, and consumer-cutesy emoji-driven UI.

Design principles: (1) calm by default, intelligence on demand — lead with a polished traveller
surface and reveal methodology through deliberate disclosure; (2) every claim carries its receipt —
quoted evidence and traceable reasoning behind every score; (3) serve two minds from one surface —
friendly to a traveller, rigorous to an analyst; (4) editorial restraint over dashboard density; (5)
honest by construction — surface uncertainty, never overclaim.

Accessibility: the build targets sensible practice (AA text contrast, visible focus states,
keyboard navigation, a focus-trapping modal that returns focus on close, prefers-reduced-motion
alternatives, and 44px mobile touch targets), while accessibility is not the primary investment for
this hackathon build.

---

## 10. Results and evaluation (all key metrics)

Boilerplate-trap ablation (correlation of derived sentiment with the star rating): a crude
bag-of-words lexicon reaches 0.48; aspect analysis with boilerplate included reaches 0.73; the
project's boilerplate-stripped ABSA reaches 0.80 — about 1.65× the crude baseline. Boilerplate
inclusion alone costs about 0.07 of correlation. Interpretation: the naive read makes ratings look
like noise; the project proves that is the boilerplate and recovers the true signal.

Personalization face-validity: for each of the 50 profiles, the recommended top-5 scores +0.335
higher on that profile's priority aspects than the city/global average, and this lift is positive
for 100% of the 50 profiles.

Temporal reasoning: only 1 of 14 aspects shows even weak, incoherent seasonality under a strict
gate, so the system reports per-hotel drift instead of seasons; about 11 statistically significant
drift trends survive across 10 hotels (Mann-Kendall, quarterly), with confidences up to about 99%.

Rating-versus-reality: hotels are over- or under-rated by -0.23 to +0.44 stars relative to their
measured experience, each with a named driver aspect.

Trust-score validation: high-trust reviews show higher rating-text agreement than low-trust ones,
confirming the score behaves as intended; the verified flag, by contrast, is not discriminative
here (0.865 versus 0.863 agreement).

Schema-conformance validation (see Section 11): against the toolkit's reference sample for profile
P01, the engine independently reproduces 4 of the 5 reference hotels (3 at the exact rank) and the
identical set of desired dimensions.

These metrics are produced by pipeline/evaluate.py and stored in data/artifacts/eval.json.

---

## 11. Output schema conformance (the deliverable format)

The toolkit provides a sample output schema for validation. The required shape, per profile, is:
profile_id; archetype (a snake_case key); desired_dims (an array of desired dimension names);
top_hotels (an array of five, each with rank, hotel_id, hotel_name, hotel_category, and score).

The reference sample for P01 lists, in order: H044 Hotel del Aurora, San Francisco (4-star); H010
Hotel del Plaza, Tokyo (3-star); H093 Hotel Harbour, Seoul (5-star); H002 Hotel Belmont, Singapore
(4-star); H011 The Orchid, Bangkok (4-star). Its desired_dims are safety, local_culture,
location_central. The picks span multiple cities, which confirms the validation case is
profile-driven and global (no city constraint, no free-text).

The engine emits exactly this schema via the function schema_output() and the endpoint
GET /api/schema/{profile_id}, and generates all 50 profiles into data/artifacts/recommendations.json
via pipeline/gen_submission.py. For P01, the engine's independent output is H044 (rank 1), H011
(rank 2), H093 (rank 3), H002 (rank 4), and one more — matching 4 of the 5 reference hotels, with
H044, H093, and H002 at the exact same ranks, and the identical desired_dims set. This is strong
external evidence that the approach is sound.

Two documented differences (the schema is validated on fields, not exact values): the score is
emitted on a 0-to-5 scale (higher is better) using the project's own fit metric, so magnitudes
differ from the reference's own scoring; and the archetype uses the project's taxonomy (for
example, solo_culture_explorer) rather than the reference's naming (solo_female_culture), because
the toolkit did not publish an archetype vocabulary.

---

## 12. Deliverables status

Mandatory deliverables and their status:
Solution Summary — done (SOLUTION_SUMMARY.md).
Source code repository / project files — done.
README with setup instructions — done (README.md).
Assumptions made — done (ASSUMPTIONS.md).
Limitations — done (LIMITATIONS.md).
Future improvements — done (in LIMITATIONS.md).
Working prototype — done (FastAPI backend plus React app, verified end-to-end).
Schema-conformant output — done (recommendations.json plus the /api/schema endpoint).
Presentation deck (6 to 8 slides) — remaining (to be produced by the participant).
Demo video (3 to 5 minutes of the working model) — remaining (to be recorded).
Submission — remaining: package everything into a single OneDrive folder set to "Everyone can view"
and email the link to careers@expediagroup.com.

---

## 13. Assumptions

The output conforms to the toolkit's provided sample schema (profile-driven, global). The city is
derived from the hotel name (format "Name, City"). Aspect sentiment is derived from text, never from
stars, because stars are only weakly and misleadingly correlated with the text before boilerplate is
stripped. Deterministic template ABSA is valid here because the corpus is a closed set of 105
templates; an embedding fallback handles out-of-vocabulary text. The 12 boilerplate openers and
closers are treated as noise and stripped. Profile distractor fields (flights, multi-city) are
ignored. Budget-to-category is a soft preference, and the verified flag is only a light prior because
it is not discriminative here. Temporal drift is quarterly and significance-gated; seasonality is
not reported because the data does not robustly show it. The LLM is used only for phrasing.

---

## 14. Limitations

The deterministic ABSA is tuned to this specific corpus (perfect here, but real reviews are
open-vocabulary; the embedding fallback mitigates this but was not benchmarked on external text).
The dataset is synthetic, so some real-world messiness is absent (verified does not predict
reliability; sentiment is clause-clean; there is little true seasonality), and the metrics reflect
this clean structure. There are no ground-truth relevance labels, so recommender quality is validated
by face-validity, ablations, and the reference-schema match rather than human judgements. Hotels
cover only 4 to 7 aspects, so a desired aspect with no evidence is penalized and flagged rather than
inferred. Small cities (New York has 2 hotels) return fewer than five results by design. The Trust
Score has limited spread on this clean data. The default local LLM is large, so summaries are
on-demand with a template fallback.

---

## 15. Future improvements

Fine-tuned or zero-shot open-vocabulary ABSA benchmarked against the deterministic map; semantic
evidence retrieval over a vector index so free-text intent retrieves the most relevant supporting
quotes; learned personalization from booking/click feedback and collaborative signals; change-point
detection on the drift series (not just monotonic trends) to catch step-changes like renovations;
an operator alerting feed with thresholds and week-over-week deltas; confidence intervals surfaced
everywhere with low-evidence claims auto-suppressed; multilingual and real-data ingestion; and
spam/duplicate-review defence to make the Trust Score matter more.

---

## 16. Impact and business value

For the traveller: trustworthy, personalized matching that survives star inflation and fake-sounding
filler reviews — the right hotel for this person, with proof. For Expedia and hotel operators: review
intelligence that turns 50,000 noisy reviews into (a) early-warning drift alerts for declining
properties, (b) rating-versus-reality gaps that expose where stars mislead ranking and merchandising,
and (c) a trust layer that down-weights low-signal reviews. This is real marketplace value, not a
class project.

---

## 17. What makes it different (differentiators)

Evidence-first outputs: every score, recommendation, and insight cites the specific review sentences
behind it. A per-review Trust Score and a rating-versus-reality metric, both born directly from the
data's own design (the boilerplate and the weak rating-text correlation). Intellectually honest
temporal reasoning: report drift only when statistically significant, and refuse to fabricate
seasonality the data does not show. Distractor-aware intent parsing that discards travel-logistics
noise. An explainable, deterministic ranking with the language model quarantined to phrasing — which
directly answers the question "is this just an LLM guessing?" with "no, and here is the math." And
all of it flows from one shared cube serving both a traveller experience and an operator experience.

---

## 18. Key facts and numbers (quick-reference cheat sheet)

Reviews: about 50,000. Hotels: 120. Cities: 20. Hotel categories: 3-star, 4-star, 5-star. Rating
scale: 1 to 5. Verified share: about 82%. Date span: January 2024 to December 2025 (24 months).
Profiles: 50, grouped into 12 archetypes. Aspects modelled: 14.

Distinct sentence templates in the corpus: 105 (top 100 cover about 98%). Generic boilerplate
templates: 12 (six openers, six closers), present in about one in three reviews. Substantive
templates mapped to aspects: 93. Substantive aspect-clauses tagged: about 113,526. Cube rows: about
15,221. Build time: about 4 to 5 seconds.

Sentiment-vs-rating correlation: crude lexicon 0.48; with-boilerplate ABSA 0.73; boilerplate-stripped
ABSA 0.80 (about 1.65× the crude baseline). Personalization lift: +0.335, positive for 100% of 50
profiles. Seasonality: 1 of 14 aspects (borderline, incoherent) — reported as drift, not seasons.
Significant drift trends: about 11 across 10 hotels (Mann-Kendall, quarterly), up to about 99%
confidence. Rating-vs-reality gap range: -0.23 to +0.44 stars (mean about +0.06). Verified-flag
reliability: not discriminative (0.865 vs 0.863 agreement). Schema validation for P01: 4 of 5 hotels
match the reference (3 at the exact rank), identical desired_dims set.

---

## 19. Anticipated judge questions and answers (FAQ)

Q: Is this just an LLM guessing? A: No. The ranking is deterministic, traceable arithmetic — each
aspect's contribution is the priority weight times the hotel's evidence fit, summed with a budget
term to a match percentage that you can recompute by hand. The LLM only phrases the optional
natural-language summary, and it is fed the quoted evidence and told not to invent.

Q: How do you handle contradictions? A: Three ways. Within a review, aspect-level sentiment captures
mixed opinions (positive on location, negative on cleanliness). Across reviewers, the operator view
shows the distribution per aspect (for example, service 72% positive but a persistent 18% citing
rudeness) rather than averaging it away. Between the stars and the text, the rating-versus-reality
metric surfaces the gap and its driver aspect.

Q: Where is the seasonality the brief mentions? A: The data does not robustly show it. We ran a
strict seasonality gate; only one aspect flags and its shape is noise. Rather than fabricate seasons,
we report genuine per-hotel temporal drift over two years, with a significance test, and say "stable"
when there is no real trend. This intellectual honesty is deliberate.

Q: Did you use RAG? A: RAG is one allowed approach, not required. We use sentence-transformer
embeddings for open-vocabulary semantic intent and for evidence, but the core aspect extraction is a
deterministic template map, which is more precise and explainable on this templated corpus.

Q: Why is your output schema's score different from the sample's? A: The schema is validated on
fields, not exact values. Our score is our own fit metric on a 0-to-5 scale (higher is better); the
reference uses its own scoring formula. What matters is that the fields match and the ranking is
sound — and independently, our top-5 for P01 matches 4 of the reference's 5 hotels.

Q: Does it work on cities with few hotels? A: Yes, gracefully — small cities like New York (2
hotels) simply return fewer than five results, and hard constraints (like step-free access) can
narrow the set further, which the interface states honestly.

Q: What is the single most important technical insight? A: That the reviews are a closed set of 105
templates, one third of which is randomly-attached boilerplate. Recognising and stripping that
boilerplate is what turns an apparent 0.48 "ratings are noise" signal into a real 0.80 aspect signal
— and it is the reason a naive solution produces confidently wrong answers on this dataset.

---

## 20. One-paragraph pitch (for an intro or an audio overview)

Star ratings lie, but the reviews don't. This Hotel Review Intelligence Engine reads 50,000 hotel
reviews the way a careful human would — aspect by aspect, over time — and it starts by throwing out
the filler that fools naive sentiment models, which alone lifts the correlation between text and
rating from 0.48 to 0.80. On top of one shared "evidence cube," it serves two audiences: a traveller
gets a personalized top-five where every pick shows the exact quoted reviews and the arithmetic
behind its score, and a hotel operator gets performance-over-time, statistically-validated drift
alerts, and a rating-versus-reality read that exposes where the stars mislead. It is deliberately
honest — it refuses to invent seasonality the data doesn't show — and deliberately transparent, with
a language model used only to phrase summaries, never to decide. When measured against the
challenge's own reference output, the engine independently reproduces four of five recommended
hotels. Evidence, not guesses.
