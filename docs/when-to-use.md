# When do the extra council calls pay off?

Short answer from our own data: **sparingly, and mainly at stop/change-direction moments — not on every step.**

This note is a routing heuristic derived from two small experiments, not a proven rule.

## The data we have

| Experiment | Design | Result |
|---|---|---|
| Field A/B ([docs/ab-experiment.md](ab-experiment.md)) | n=1 target, 1h47m, council at every fork vs single model | council cheaper per finding (~45%), earlier first finding (~9 min), fewer dead ends; single model produced more raw findings |
| Matched examples ([docs/matched-examples.md](matched-examples.md)) | 8 synthetic decisions, same model, blinded judge, 5×0–2 rubric | same primary direction in 8/8; council mean 10.00 vs 9.63 (3 wins of +1, 5 ties, 0 losses); cost ~34× |
| Worked example ([docs/decision-example.md](decision-example.md)) | 1 synthetic decision | same direction; chairman stricter on premature "confirmation"; ~35× cost |

## Where the council added something (the +1s)

- **Sunk cost / budget reallocation** — added a behavioural stop rule and counter-evidence.
- **A timing anomaly with a confound** — proposed controlled sampling instead of concluding from a single slow response.
- **Contradictory responses** — added an explicit stop rule and a precondition before calling something a finding.

## Where a single call was already enough (ties)

- A clearly-evidenced dead-end pivot after a WAF block.
- Scope boundary on a shared IP (out-of-scope host: just don't touch it).
- Request budget under a rate limit.
- State-changing verification on real data.
- Wrap-up decision.

## Rule of thumb

**Spend the 13 calls when all three hold:**

1. the decision is about **whether to stop / switch direction** (not how to execute the next step);
2. the evidence is **ambiguous, confounded or contradictory**, so a wrong call costs hours of budget or an irreversible action;
3. the single model's answer would be hard to audit afterwards (a decision record helps).

**Skip the council (single call) when:**

- the evidence points to one obvious next step and the step is cheap and reversible;
- it is a routine parameter or bookkeeping choice with immediate feedback;
- you are short on budget and the direction is not in doubt.

**Cost framing:** council ≈ 13 calls / ~34× tokens per decision in our synthetic runs. If the thing being decided can waste more than ~30 baseline calls (an hour of exploration, a destructive action, a lockout), the premium is easy to justify; otherwise call it once.

## Limits

- n=1 field target + 8 synthetic decisions; judge is the same model family; scenarios authored by us; one run per cell.
- These are directional observations, not a validated routing model. Treat the rule as a starting point and measure on your own task distribution.
