# Limitations & future improvements

## Limitations

- **Deterministic ABSA is tuned to this corpus.** The 105-template map gives 100% coverage and
  perfect precision *here*, but real-world reviews are open-vocabulary. The embedding fallback
  mitigates this but was not tuned/benchmarked on external review text.
- **Synthetic data.** The dataset is generated, so some real-world messiness is absent:
  `verified` doesn't predict reliability, sentiment is clause-clean, and there is little true
  seasonality. Metrics (e.g. 0.80 corr, +0.335 lift) reflect this clean structure.
- **No ground-truth relevance labels.** Recommender quality is validated by *face-validity /
  ablation* (priority-aspect fit vs baseline), not against human judgements.
- **Sparse aspect coverage.** Hotels cover only 4–7 aspects; when a user prioritises an aspect a
  hotel has no reviews on, we penalise + flag it ("no evidence") rather than infer it.
- **Small cities.** New York (2 hotels) / Amsterdam (3) return fewer than 5 results by design.
- **Trust Score has limited spread** on this clean data (0.56–1.0); its value is mostly the
  boilerplate-stripping and the transparency it exposes, not dramatic re-ranking.
- **LLM latency.** The default local model (qwen3-coder:30b) is large; summaries are on-demand
  and fall back to a template. A small instruct model (e.g. llama3.2:3b) is faster for demos.

## Future improvements

- **Fine-tuned / zero-shot ABSA** (e.g. a small transformer or LLM extractor) to generalise
  beyond the template vocabulary, benchmarked against the deterministic map as ground truth.
- **Semantic evidence retrieval** — embed all clauses in a vector index so free-text intent
  retrieves the *most relevant* supporting quotes per hotel (currently highest-trust exemplars).
- **Learned personalisation** — replace hand-set aspect weights with weights learned from
  booking/click feedback; add collaborative signals across similar profiles.
- **Change-point detection** on the drift series (not just monotonic trend) to catch step
  changes (e.g. a renovation or management change) and alert operators earlier.
- **Aspect-conditional rating-vs-reality** surfaced as an operator alerting feed with
  thresholds and week-over-week deltas.
- **Confidence intervals everywhere** — show CIs on aspect scores and drift, and suppress
  low-evidence claims automatically.
- **Multilingual + real-data ingestion** pipeline, and de-duplication / spam-review defence for
  the Trust Score to matter more.
