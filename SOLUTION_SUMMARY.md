# Solution Summary

**Problem statement (PS2 — Hotel Review Intelligence Engine).** Build an AI system that analyses
hotel reviews and ratings to assess performance over time, detect aspect-level and temporal
sentiment shifts, and generate personalised, evidence-based recommendations from a user profile
and semantic intent.

**The user / business problem.** Travellers can't trust star averages — reviews are noisy,
contradictory, and full of filler; the "best-rated" hotel is often not the best *for you*.
Operators and a marketplace like Expedia need early, trustworthy signals about *which* aspects of
*which* hotels are slipping, beneath a flat star average. Both problems require reading the
*text*, per aspect, over time — not the rating.

**Proposed solution.** One **Aspect × Time × Trust cube**, precomputed from all 50k reviews, that
powers two lenses:
- **Traveller** — a profile + free-text intent is parsed into an aspect-priority vector (travel-
  logistics distractors discarded, hard constraints like step-free applied as gates), then hotels
  in the resolved city are ranked by evidence-weighted aspect fit. Every recommendation cites the
  actual review sentences behind it, shows a **rating-vs-reality** gauge, and lists honest caveats.
- **Hotel intelligence** — per-hotel aspect scorecards, **significance-gated temporal drift**
  (Mann-Kendall), rating-vs-reality gaps with a driver aspect, and contradiction analysis.

The technical core is a discovery: the corpus is only **105 sentence templates**, ~1/3 of them
random boilerplate. Stripping that boilerplate lifts sentiment↔rating correlation from **0.48**
(crude) to **0.80**, turning "the ratings look like noise" into a trustworthy, explainable signal.
Personalisation lifts priority-aspect fit **+0.335** over baseline for **100%** of the 50 profiles.
A local LLM adds natural-language explanations, grounded only in the retrieved evidence.

**Expected value / impact.**
- *Traveller:* trustworthy, personalised matches that survive star inflation and filler reviews —
  with proof, not vibes.
- *Marketplace / operator:* review intelligence that (a) flags declining properties early via
  drift alerts, (b) exposes rating-vs-experience gaps that mislead ranking, and (c) provides a
  trust layer that down-weights low-signal reviews — directly improving ranking, merchandising,
  and guest trust.

**Differentiators.** Evidence-first outputs (quoted receipts on every claim); a per-review Trust
Score and rating-vs-reality metric born from the data's own design; intellectually-honest temporal
reasoning (drift, not fabricated seasons); and distractor-aware semantic intent parsing — all from
one shared cube serving both a traveller and an operator experience.
