# Architecture

## Council debate (on-demand)

```
caller (agent at a fork)
  │  {"question": "...", "context": "...", "rounds": 2}
  ▼
council_debate.py
  ├─ round 1: 6 personas in parallel (ThreadPoolExecutor)
  │    each: system persona prompt + topic/context, temp 1.1
  ├─ round 2: each persona sees its own round-1 opinion + all others'
  │    prompt: "point out others' mistakes and risks, absorb strengths,
  │             output only your final recommendation", temp 1.0
  ├─ chairman: reads all final opinions, temp 0.4, 2000 tokens
  │    output: path (primary+backup) / first step / rejected options / intel needed
  ├─ full transcript → council_result_<ts>.md in cwd (auditable)
  └─ returns SHORT digest (topic + chairman decision + file path)
       → keeps agent context lean; no 40KB transcripts in the loop
```

Design decisions that matter:

- **Two rounds are load-bearing.** Round 2 is where real correction happens (budget disputes, "untested ≠ cheap" fallacies, factual errors in round-1 opinions).
- **The "authorized platform" framing is load-bearing.** Removing it measurably increases refusal rates (5/6 personas empty replies observed in early experiments on safety-aligned models).
- **Parallel personas + barrier.** 6-way parallel with 8 workers; wall time is bounded by the slowest persona.
- **Empty-reply retry** (temp 0.7) for one retry per persona.

## Persistent daemon (always-on)

```
loop (poll 5s, configurable)
  for each watched task:
    max(activity.id) > last seen?
      └─ collect last ≤12 text/tool_use summaries
         rate limit: ≥ min_interval_s since last briefing (default 120s)
         └─ short debate (6 personas ≤200 words, chairman ≤300 words)
            ├─ INSERT war_room row (agent_key=council_daemon)
            └─ push into task main session (platform chat API)
                 → wakes the planner; briefings flow into the next round
```

Why this beats "only on-demand councils":

- Workers never block waiting for advice; the debate overlaps their execution in wall time.
- Trigger-based (new activity) + rate-limited: no idle token burn.
- Briefings land in two channels (war-room for all agents, task session for the planner) — the advice reaches whoever is about to make a decision.

## Latency budget (measured on DeepSeek-chat)

| Step | Time |
|---|---|
| activity lands → daemon notices | ≤5s (poll) |
| short debate (6 parallel + chairman, ≤500 tokens each) | 30–60s |
| briefing → war-room + task push | ~1s |
| **total: new intel → advice in task context** | **~1 min** |

On-demand councils (1600-token personas, 2 rounds): 3–5 min wall time. For speed-sensitive deployments, cap persona output (the daemon profile is already short).
