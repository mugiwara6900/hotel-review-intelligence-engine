# Assumptions

1. **Output conforms to the toolkit's provided sample schema.** The validation schema is
   `{profile_id, archetype, desired_dims[], top_hotels:[{rank, hotel_id, hotel_name,
   hotel_category, score}]}` — profile-driven and global (no city / free-text; the sample's P01
   picks span multiple cities). We emit exactly this via `schema_output()`
   (`GET /api/schema/{profile_id}`) and generate all 50 profiles into
   `data/artifacts/recommendations.json` (`pipeline/gen_submission.py`). Naming: `desired_dims`
   is our profile→aspect-priority parse mapped to the sample's dimension names (safety,
   local_culture, location_central, …); `archetype` is a snake_case slug of our persona
   archetype (our taxonomy, e.g. `solo_culture_explorer`); `score` is our fit metric on a 0–5
   scale (higher = better). The richer app response (`POST /api/recommend`) adds quoted
   evidence, trust, rating-vs-reality, trends, and caveats on top. Sanity check: our independent
   engine reproduces 4 of the sample's 5 hotels for P01 (3 at the exact rank) and the identical
   `desired_dims` set — evidence the approach is sound.

2. **City is derived from the hotel name.** `hotel_name` is formatted `"<Name>, <City>"`; the
   city (20 of them) is parsed from after the last comma. Recommendations are city-scoped
   because travellers compare hotels within a destination, not across continents.

3. **Aspect sentiment is derived from text, not stars.** Because star↔text correlation is only
   moderate and ~1/3 of reviews carry boilerplate, we rank on **aspect sentiment**, never on
   raw stars. Stars are shown separately as a weak signal (and drive the rating-vs-reality gap).

4. **Deterministic template ABSA is valid here** because the corpus is closed (105 sentence
   templates, top-100 cover 98%). We hand-mapped the 93 substantive templates to
   (aspect, polarity) with 100% coverage. An embedding nearest-prototype fallback handles any
   out-of-vocabulary text a judge might paste in.

5. **Boilerplate list.** These 12 openers/closers are treated as noise and stripped before
   sentiment (each has an avg star rating ≈ the global 3.65, i.e. randomly attached):
   *second time staying…, stayed here for a few nights, stopped here on a longer trip,
   we had high hopes…, booked this for a short trip, chose this hotel based on the reviews,
   decent for one night…, would book again…, mixed feelings overall…, overall a solid choice,
   would consider returning, not sure I'd come back.*

6. **Profile distractors are ignored.** "direct flights", "multi-city routing",
   "premium-cabin", "layover", "routing" appear in profiles but never in reviews (0 occ), so
   they carry no signal for hotel selection and are removed before intent parsing.

7. **Budget → category is a soft preference** (0.20 weight), not a hard filter, inferred from
   persona/query wording (luxury/"no object" → 5-star; shoestring/backpacker → 3-star;
   mid-range/expense-account → 4-star). `verified` is used only as a light trust prior because
   it was found **not** to predict review reliability in this dataset.

8. **Trust Score** ∈ [0,1] = 0.50·(rating–text agreement) + 0.20·(1 − boilerplate ratio) +
   0.15·verified-prior + 0.15·has-substantive-content. It weights aggregation; recency
   (12-month half-life relative to 2026-01) is a separate freshness weight.

9. **Temporal drift is quarterly and significance-gated.** Monthly buckets (~14 reviews/hotel
   split over 14 aspects) are too sparse; we aggregate to 8 quarters and report a trend only
   when Mann-Kendall p < 0.05 with a meaningful slope — otherwise "stable / no significant
   change." We do **not** report calendar seasonality, which the data does not robustly show.

10. **LLM is for phrasing only.** When enabled, a local open-source model is fed *only* the
    structured recommendation (aspects, sentiments, quoted evidence) and instructed not to
    invent facts. A deterministic template is the default so results are reproducible offline.
