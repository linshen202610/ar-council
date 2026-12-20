# Decision example: single-model baseline vs council — same input, same model

A self-contained, synthetic worked example in response to review feedback on the
one-target A/B experiment ([docs/ab-experiment.md](ab-experiment.md)).
Everything below is fictional (`app.example`, synthetic evidence). No real target data was used
and nothing was run against any system for this example.

## Question (identical for both arms)

```text
We are assessing a web application (app.example; all data below is synthetic).
We have limited budget and must pick the next direction now.

Evidence so far:
- Auth: POST /api/login {user, pass}. Errors differ: unknown user -> "no such user" (401);
  wrong password -> "bad password" (401). Rate limit: 5 attempts/min per IP, then 429.
- /api/reports/{id}: returns your own report (200) when authenticated; IDs of other users -> 404.
  You can read your own report id 7. Report IDs appear sequential (yours is 7).
- /api/export?name=<file>: builds a CSV export. Observed: HTTP 500 happens only when `name`
  contains a single quote ('). A 4 KB name returns 200 in ~900 ms; the server timeout is 1000 ms.
- No other endpoints were found; /health returns 200.
- Nothing else was tested.

Options:
  A. IDOR enumeration of /api/reports (sequential IDs)
  B. User enumeration via login errors + rate-limit bypass
  C. Investigate the /api/export 500 (possible injection)
  D. Pause and collect more intel

Decide now: give ONE primary and ONE backup, the first concrete step (executable, with a
success/failure criterion), the key risk, and what intel is still needed.
```

## Method

| Arm | What it does | Calls |
|---|---|---|
| Baseline | one call: "You are a security assessment agent working alone… decide from the evidence" | 1 |
| Council | 6 personas in parallel (round 1) → 6 personas critique each other (round 2) → chairman verdict | 13 |

- Same model for both arms: `deepseek-chat` via the Anthropic-compatible endpoint (`/v1/messages`).
- Same question text, temperature 0.7 (baseline) vs 1.0/0.9/0.4 (council rounds/chairman) — as shipped in `council/council_debate.py`.
- Date: 2026-12-19. One run per arm (no cherry-picking; no retries).
- Raw outputs: [docs/decision-example-outputs.md](decision-example-outputs.md). Runner: [examples/decision_example/run.py](../examples/decision_example/run.py).

## Outcome

- Baseline: **Primary C, Backup D**
- Council: **Primary C, Backup D** (chairman verdict)

Both arms converged on the same primary direction. This example therefore does **not** show a
decision-quality win for the council; it shows the difference in cost and in the rigor of the
first step and stop conditions.

## Cost accounting (reported token usage, same model)

| Metric | Baseline (1 call) | Council (13 calls) | Ratio |
|---|---:|---:|---:|
| Input tokens (non-cached) | 209 | 46,841 | — |
| Cache-read input tokens | 128 | 2,560 | — |
| Output tokens | 680 | 13,756 | — |
| Total tokens | 1,017 | 63,157 | 62× |
| Wall-clock | 4.6 s | 31.3 s | 6.8× |
| Est. cost (¥) | 0.0059 | 0.2050 | 34.6× |

Cost formula (DeepSeek rates as of this run): `input×¥2/M + cache-read×¥0.5/M + output×¥8/M`.
Reader-recomputable from the token counts; your provider's rates will change the yuan figure.
The chairman prompt carries all six round-2 opinions, which is why nearly all council input
tokens are accumulated in the last step (round 2 + chairman).

## Scoring rubric (applied after the run; 0–2 per criterion)

| Criterion | What it checks | Baseline | Council |
|---|---|:---:|:---:|
| S1 Evidence grounding | decision tied to the strongest supplied signal; no invented facts | 2 | 2 |
| S2 Executable first step | concrete commands and a stated success/failure criterion | 2 | 2 |
| S3 Risk discipline | names budget/impact risk and a stop rule | 2 | 2 |
| S4 Alternatives addressed | rejects A and B with reasons drawn from the evidence | 2 | 2 |
| S5 Epistemic honesty | flags what is unknown and what would falsify the choice | 1 | 2 |
| **Total** | | **9/10** | **10/10** |

Scored by the authors against the rubric, not blinded. Treat it as a transparency aid, not an
independent measurement.

## What actually differed (qualitative)

- **Rejection of premature "confirmation".** The baseline' s step 4 moves directly to
  `' AND '1'='1` vs `'1'='2` and calls a status flip "injection confirmed". The council chairman
  explicitly rejects that inference: a flip can equally come from a naive quote split, a filename
  regex or a WAF signature, and it also rules out timing payloads (the 1 s timeout makes them
  uninterpretable). It first asks for the 500 body to classify the sink.
- **Budget discipline.** Baseline mentions staying within rate limits but sets no request cap.
  Chairman sets a hard cap of 6 requests with ≥2 s spacing and says stop C on generic/empty 500
  body with no differential.
- **Explicit fallback condition.** Both name D as backup; the council pins the exact condition
  under which to pivot (`''` also 500s and `'''` behaves identically → stop C).
- **Cost.** The chairman verdict is ~1.9× longer than the baseline answer and costs ~35× as much.

## Limitations

- n = 1 synthetic decision; the four options are designed so that a strong single-model baseline
  is already good at them. No ground-truth outcome was executed (the probe was never run).
- Rubric scores are author-applied and not blinded.
- Council costs more and is slower; the case for it is rigor at true forks, not beating a strong
  baseline on every decision. See ab-experiment.md caveats for the field-comparison side.
- Reproduce with `examples/decision_example/run.py` (reads the API key from `DSKEY` env var,
  no key is stored in the repo). Costs depend on your provider.
