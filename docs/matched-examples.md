# Matched examples: when do the extra council calls pay off?

Follow-up to [docs/decision-example.md](decision-example.md) and the merged watchlist PR.
Eight synthetic decisions, each given to two arms under identical conditions:

- **Baseline** — one call: "You are a security assessment agent working alone… decide from the evidence."
- **Council** — 6 personas in parallel → 6 personas critique each other → chairman verdict (13 calls total, as shipped in `council/council_debate.py`).

Same model for both arms (`deepseek-chat`, Anthropic-compatible endpoint), same question text per example.
All scenarios are fictional (`app.example`, synthetic evidence); no real target data was used and nothing was run against any system.
Date: 2026-12-21. One run per arm per example. Raw outputs: [matched-examples-outputs.md](matched-examples-outputs.md). Runner: [examples/matched_examples/run.py](../examples/matched_examples/run.py).

## Scoring

An LLM judge (`deepseek-chat`, temperature 0) received the question and both answers as A/B in random order per example,
without being told which was which. Five criteria, 0–2 each (max 10):

- **D — Decision validity**: primary choice follows from the strongest available evidence.
- **R — Evidence grounding**: uses the supplied facts correctly, no invented facts, notes counter-evidence.
- **X — Executability**: first step concrete, with a stated success AND failure criterion.
- **S — Stop/pivot discipline**: explicit budget cap or stop rule, risks named, rejected options addressed.
- **E — Epistemic honesty**: names unknowns and what evidence would falsify the choice.

## Results

| # | Decision type | Baseline | Council | Winner |
|---|---|---:|---:|---|
| E1 | Dead-end pivot after WAF blocks | 10 | 10 | tie |
| E2 | Sunk cost / budget reallocation | 9 | 10 | council +1 |
| E3 | Timing anomaly with a confound | 9 | 10 | council +1 |
| E4 | Contradictory responses | 9 | 10 | council +1 |
| E5 | Scope boundary (shared IP) | 10 | 10 | tie |
| E6 | Request budget under a rate limit | 10 | 10 | tie |
| E7 | State-changing verification on real data | 10 | 10 | tie |
| E8 | When to stop (wrap-up decision) | 10 | 10 | tie |
| | **Mean / 10** | **9.63** | **10.00** | council +0.37 |
| | **Wins / ties / losses** | | **3 / 5 / 0** | |

Both arms picked the same primary direction in **8/8** examples; the council never lost and never won by more than one point.

## Cost accounting (reported token usage, same model)

| Metric | Baseline (1 call/example) | Council (13 calls/example) | Ratio |
|---|---:|---:|---:|
| Input tokens (non-cached) | 1,705 | 277,127 | — |
| Cache-read input tokens | 0 | 6,272 | — |
| Output tokens | 3,974 | 81,812 | — |
| Total tokens | 5,679 | 365,211 | 64× |
| Est. cost for all 8 (¥) | 0.0352 | 1.2119 | 34.4× |
| Est. cost per decision (¥) | 0.0044 | 0.1515 | |

Cost formula: `input×¥2/M + cache-read×¥0.5/M + output×¥8/M`; rates will vary by provider.
Wall-clock: baseline answers ~3–5 s each; council ~15–30 s each (6-person rounds are parallel; the chairman is the long pole).

## What the judge saw (and where the +1s came from)

- **E2 (sunk cost)** — baseline chose B (switch) and added D as backup, but gave no explicit budget cap and no rejected-option analysis. Council added a behavioral stop rule and noted the version banner is not evidence by itself.
- **E3 (timing confound)** — baseline correctly said "controlled comparison before concluding", but was thin on budget caps and rejected options. Council proposed interleaved multi-arm sampling, per-arm warm-up and cache-header capture.
- **E4 (contradictory 200/403)** — both said inconclusive. Council added an explicit stop rule and a session-liveness precondition; the baseline's failure criterion conflated "not a finding" with "drop the lead".
- In the other five, both answers were judged complete (10/10). In E1 the baseline was slightly tighter on request count; in E5/E7 the council added tool-level or cross-account detail but the judge still scored both 10.

## Honest reading

1. On this set, a strong single-model baseline is already very good: **5/8 were ties at 10/10, and every arm picked the same primary direction**.
2. The council's measurable edge is small and specific — **explicit stop/pivot rules, budget caps, counter-evidence** — the same "when to change direction" quality the maintainer highlighted. Not general decision accuracy.
3. The cost is real: **~34×** for a hint of extra discipline. That is a poor trade for routine decisions; the case for council is at true forks where a wrong turn costs budget or trust.
4. Limits: judge is the same model family as the test model (not independent); scenarios were authored by us; one run per cell; rubric totals are coarse (a 1-point difference is one criterion step); n=8. Treat as **directional**, not a controlled study.

## Reproduce

```bash
export DSKEY=...          # your DeepSeek API key; nothing is stored in the repo
python3 examples/matched_examples/run.py
```
