# AR Council

**Council of Experts for the AR platform — make LLM pentest agents deliberate like a real red team.**

> Listed in the [awesome-ai-security-tools Watchlist](https://github.com/scadastrangelove/awesome-ai-security-tools/blob/main/WATCHLIST.md). If this helps your work, a ⭐ helps others find it.

**What's inside:** a drop-in on-demand council tool · an always-on anomaly watchdog daemon · a self-contained synthetic decision example with cost accounting · eight matched baseline-vs-council examples · the production planner/worker system prompts. Start with [Quick start](#quick-start), then [When to use it](docs/when-to-use.md).

Two components for the AR autonomous pentest platform (war-room + activity log):

| Component | Mode | What it does |
|---|---|---|
| `council/council_debate.py` | **On-demand** (blocking) | A "council tool": 6 personas debate a decision point in two parallel rounds, a chairman synthesizes the final decision. Call it at forks: direction choice, parameter adaptation, dead-end pivots. |
| `daemon/council_daemon.py` | **Always-on** (non-blocking) | A "staff advisory group": watches task activity, fires short debates on new intel, posts briefings to the war-room and pushes them into the task session to wake the planner. Workers never wait — advice flows into their next round. |

## Why

Single-model agents make fast decisions but repeat dead ends, chase false positives, and burn tokens on trails that should have been killed at the fork. A council of adversarial personas (researcher / engineer / pentester / weaponizer / intel / reviewer + chairman) turns each fork into a real debate: people correct each other's facts, kill sunk-cost lines, and the chairman issues an executable verdict.

Measured in a controlled A/B experiment against the same target with identical templates and the same LLM chain:

| Metric | Council ON | Council OFF (single-model) |
|---|---|---|
| Time to first finding | **faster (won by ~9 min)** | slower |
| Findings (1h47m window) | 2 (both verified, zero false positives) | 4 (incl. 1 "suspected" wording, more dead-end cycles) |
| LLM cost | **~1/3 of control** | ~3.4x |
| Cost per finding | **~45% cheaper** | — |

Honest conclusion: the council does **not** produce more findings — it produces **cheaper, better-verified decisions with fewer dead ends**. Raw speed belongs to the single model; decision hygiene belongs to the council. A hybrid (council at true forks + daemon briefings in the background) gets both.

Full methodology and raw data: [docs/ab-experiment.md](docs/ab-experiment.md).

Worked decision example — same input given to a single-model baseline and to the council, with scoring rubric and token/cost accounting (synthetic data, no real target): [docs/decision-example.md](docs/decision-example.md).

Matched examples — eight synthetic decisions (pivot after WAF block, sunk cost, timing confound, contradictory evidence, scope boundary, rate-limit budget, state-changing verification, wrap-up) run through both arms with a blinded judge: [docs/matched-examples.md](docs/matched-examples.md). Rule of thumb for when the 13 calls are worth it: [docs/when-to-use.md](docs/when-to-use.md).

## Architecture

```
                ┌──────────────────────────────────────────────┐
                │              the AR platform              │
                │  war-room (shared board)   activity log  │
                └───────▲───────────────────────▲───────────────┘
                        │ posts briefing        │ watches new rows
                        │                       │
   ┌────────────────────┴───────┐   ┌───────────┴──────────────┐
   │ council_debate.py (on fork)│   │ council_daemon.py (loop)  │
   │ 6 personas → 2 rounds →    │   │ short debate → briefing → │
   │ chairman decision → agent  │   │ war-room + task push      │
   └────────────────────────────┘   └───────────────────────────┘
        both call: Anthropic-compatible /v1/messages (any provider)
```

## Quick start

```bash
# 1) profile (Anthropic-compatible endpoint; any provider)
cp council/council_profile.example.json council/council_profile.json
#   edit api_key / base_url / model

# 2) on-demand council — pipe JSON in, get a short decision out
echo '{"question":"dir A vs B?","context":"...","rounds":2}' \
  | python3 council/council_debate.py

# 3) always-on daemon — set DB/platform access via env
export PGHOST=127.0.0.1 PGUSER=you PGPASSWORD=... PGDATABASE=...
export PLATFORM_URL=http://127.0.0.1:8000 PLATFORM_USER=you PLATFORM_PASS=...
cp daemon/council_daemon.example.json daemon/council_daemon.json
python3 daemon/council_daemon.py
```

## Production agent prompts

The planner & worker system prompts from a production deployment of the AR platform, exported as a study/reference bundle (desensitized — no real targets, IPs, handles, or internal paths):

- [docs/prompts/planner.md](docs/prompts/planner.md) — intent contracts (six-part + purpose/acceptance basis), graded planning budgets, dedup rules, depth-first exploration
- [docs/prompts/worker.md](docs/prompts/worker.md) — five resident modules, three-state semantics, evidence discipline, independent review, calibration log
- [docs/prompts/README.md](docs/prompts/README.md) — what they are, placeholders, and the safe-start path

## v7 worker core (Go source)

The native v7 worker core from a production build (r20): the `S` executor + async B1–B4 advisor runtime with durable journal and at-least-once feedback, plus tests. Not standalone — it needs the host modules. See [v7/README.md](v7/README.md).

## Notes

- The "authorized platform" framing in the prompts is **load-bearing**: removing it measurably increases refusal rates on safety-aligned models.
- Full council transcripts are written to the caller's working directory (`council_result_<ts>.md`) so the agent context stays lean and decisions stay auditable.
- This repo is an independent module, not a fork of any specific platform. See [SECURITY.md](SECURITY.md) before publishing anything derived from your own deployment.
- **Use only on targets you are authorized to test.** Demos should run against labs (DVWA, vulhub, your own infra).
