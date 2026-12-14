# A/B Experiment: Council vs Single-Model Decision-Making

## Design

- **Target**: one medium-size overseas digital-goods shop (same target, same surface, same start time for both arms).
- **Arm A (council ON)**: at the three decision points (attack-direction choice, parameter adaptation, dead-end pivot) the agent MUST call `council_debate` (6 personas, 2 rounds, chairman verdict) and execute the verdict.
- **Arm B (council OFF / control)**: council tool forbidden; decisions made directly by the single model in-loop (legacy mode).
- Identical: goal template, LLM chain, egress, request discipline (≤1 req/s), bookkeeping requirements.
- Isolation directive in both arms: "use only your own findings; do not reuse the other arm's facts/KB/war-room conclusions" (soft constraint).

## Results (1h47m window)

| Metric | Arm A (council) | Arm B (single) | Verdict |
|---|---|---|---|
| First finding | 12:53 (WAF bypass, medium) | 13:02 (order oracle, low) | A wins first blood by 9 min |
| Total findings | 2 (601 medium, 603 medium) | 4 (602 low, 604 medium, 605 medium, 606 low) | B wins raw count |
| Single hardest finding | unauthorized upload chain (603) | permanent "remember-me" token, no expiry (604) | B's best finding is the strongest of all |
| False-positive risk | both findings evidence-hardened (dual-egress hash attribution, param-consumption exclusions) | 606 phrased as "suspected IDOR", several dead ends (JWT alg=none rejected, SQLi blocked by WAF, 0-price product hunt) | A cleaner |
| Input tokens | 1.38B | 5.18B | B ~3.75x |
| Output tokens | 24.4M | 65.4M | B ~2.7x |
| Est. LLM cost | ~¥1170 | ~¥3960 | B ~3.4x |
| Cost per finding | ~¥585 | ~¥990 | A ~45% cheaper |

## Qualitative observations

- The council arm's debates contained real cross-correction: a budget dispute (15 vs 30-40 requests for an OIDC audit) settled with concrete numbers; "untested" ≠ "high value" fallacy called out; a CVSS-10.0 title being rejected as a priority argument ("CVSS is not a priority, only a reason to keep reading").
- The control arm produced its extra findings through sheer iteration volume (2x activity), most of which did not convert to findings.

## Interpretation

1. The council does not increase raw throughput — it is a **quality and cost control mechanism**.
2. First-blood and per-finding cost go to the council arm; absolute finding count goes to the single model.
3. Recommended deployment: council at true forks (direction / adaptation / pivot) + the always-on daemon for situational briefings; single-model execution between forks.

## Caveats

- n=1 target, ~1h47m window. This is directional evidence, not a definitive study.
- Token costs estimated with DeepSeek-V3-ish pricing (cache-hit ¥0.5/M, miss ¥2/M, output ¥8/M); your provider rates will differ.
- The isolation directive is a prompt-level soft constraint; war-room/KB were shared between arms (symmetric contamination, partially self-cancelling).

## Raw data

Both arms' activity logs were archived from the platform DB. Per-intent decision-point annotations ("decision-point type + chosen plan") are in the arm facts. Contact the author for the sanitized export if you want to re-run the analysis.
