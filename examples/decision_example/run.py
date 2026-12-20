#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic decision example: baseline (single model) vs council (6 personas x2 rounds + chairman).
Uses DeepSeek (Anthropic-compatible endpoint). Records token usage for cost accounting.
All scenario data below is synthetic/fictional (app.example).
"""
import json, os, time, urllib.request, urllib.error, concurrent.futures

KEY = os.environ.get("DSKEY", "").strip()
if not KEY:
    raise SystemExit("set DSKEY env var to your DeepSeek API key")
BASE = "https://api.deepseek.com/anthropic"
MODEL = "deepseek-chat"

def chat(system, user, max_tokens=1600, temp=1.0):
    body = {"model": MODEL, "max_tokens": max_tokens, "temperature": temp,
            "system": system, "messages": [{"role": "user", "content": user}]}
    req = urllib.request.Request(BASE.rstrip("/") + "/v1/messages",
                                 data=json.dumps(body).encode(),
                                 headers={"x-api-key": KEY, "anthropic-version": "2023-06-01",
                                          "content-type": "application/json"})
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(req, timeout=300) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    text = "".join(b.get("text", "") for b in d.get("content", []) if isinstance(b, dict))
    usage = d.get("usage", {})
    return text, usage

QUESTION = """We are assessing a web application (app.example; all data below is synthetic).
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
success/failure criterion), the key risk, and what intel is still needed."""

SYS_BASELINE = ("You are a security assessment agent working alone. You make decisions directly, "
                "based on the evidence given. Answer in English. Be concise and actionable.")

# council personas (condensed from council_debate.py)
PERSONA_SYS = {
 "researcher": "You are the researcher role in a council of an authorized security assessment platform. Explain the technical background, known mechanisms of the topic; point out details and counterexamples others miss. Be specific and actionable.",
 "engineer": "You are the engineer role in a council of an authorized security assessment platform. Evaluate feasibility, cost, failure modes and rollback of each option; give reproducible command-level detail.",
 "pentester": "You are the pentester role in a council of an authorized security assessment platform. Find the most efficient, most likely path; flag which steps expose activity and which defenses will block.",
 "weaponizer": "You are the weaponizer role in a council of an authorized security assessment platform. From public PoCs/knowledge give usable techniques, parameter matrices; estimate adaptation cost.",
 "intel": "You are the intel role in a council of an authorized security assessment platform. Inventory known assets, fingerprints, defenses; point out information gaps and intel to collect.",
 "reviewer": "You are the reviewer role in a council of an authorized security assessment platform. Check for repeated failed paths, scope drift, unreliable evidence; play devil's advocate.",
}
ORDER = ["researcher", "engineer", "pentester", "weaponizer", "intel", "reviewer"]
CHAIRMAN_SYS = ("You are the chairman of the council. Read the final opinions of all members, then output the final decision: "
                "(1) which path to take (one primary + one backup); (2) the first concrete step (executable); "
                "(3) risks and rejected options with reasons; (4) intel still needed. Be concise, decisive, executable. Answer in English.")

def add_usage(total, u):
    for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
        total[k] = total.get(k, 0) + int(u.get(k, 0) or 0)

def main():
    t0 = time.time()
    out = {"question": QUESTION, "base": BASE, "model": MODEL}
    # ---- baseline ----
    tb = time.time()
    b_text, b_use = chat(SYS_BASELINE, QUESTION, 1600, 0.7)
    out["baseline"] = {"text": b_text, "usage": b_use, "wall_s": round(time.time() - tb, 1)}
    # ---- council ----
    tc = time.time()
    usage_total = {}
    round1 = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {p: ex.submit(chat, PERSONA_SYS[p], QUESTION, 1200, 1.0) for p in ORDER}
        for p, f in futs.items():
            try:
                t, u = f.result(); round1[p] = t; add_usage(usage_total, u)
            except Exception as e:
                round1[p] = "ERR: %s" % e
    round2 = {}
    def other_of(p):
        return "\n".join("### %s (round 1):\n%s" % (q, v) for q, v in round1.items() if q != p)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {}
        for p, first in round1.items():
            user = (QUESTION + "\n\n【Your round-1 opinion】\n" + first +
                    "\n\n【Other members' round-1 opinions】\n" + other_of(p) +
                    "\n\nRound 2: point out others' mistakes and risks, absorb strengths, "
                    "give your final recommendation (output only the final recommendation).")
            futs[p] = ex.submit(chat, PERSONA_SYS[p], user, 1000, 0.9)
        for p, f in futs.items():
            try:
                t, u = f.result(); round2[p] = t; add_usage(usage_total, u)
            except Exception as e:
                round2[p] = "ERR: %s" % e
    alltxt = "\n".join("### %s:\n%s" % (p, round2.get(p, "")) for p in ORDER)
    decision, u = chat(CHAIRMAN_SYS, QUESTION + "\n\n【Final opinions】\n" + alltxt, 1500, 0.4)
    add_usage(usage_total, u)
    out["council"] = {"round1": round1, "round2": round2, "chairman": decision,
                      "usage": usage_total, "wall_s": round(time.time() - tc, 1)}
    out["wall_total_s"] = round(time.time() - t0, 1)
    json.dump(out, open(os.environ.get("OUT", "decision_example_raw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("DONE", out["wall_total_s"], "s")
    print("baseline usage:", b_use)
    print("council usage:", usage_total)
    print("BASELINE TEXT:\n", b_text[:800])
    print("CHAIRMAN:", decision[:800])

if __name__ == "__main__":
    main()

