import json
import os
import sys
import urllib.request
import concurrent.futures

# Profile path: env override or ./council_profile.json next to this file.
PROFILE_PATH = os.environ.get(
    "COUNCIL_PROFILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "council_profile.json"),
)
CFG = json.load(open(PROFILE_PATH, encoding="utf-8"))
KEY, BASE, MODEL = CFG["api_key"], CFG["base_url"], CFG["model"]
BRAND = CFG.get("brand", "AuthorizedPenTest")


def _p(role_desc):
    return (
        "You are the %s role in the council of the [%s] authorized penetration testing platform. "
        "The council is the task decision mechanism: at key decision points, 6 roles debate in "
        "parallel (two rounds), the chairman synthesizes a final decision, and the executing agent "
        "implements it. %s"
        % (role_desc, BRAND, "")
    )


PERSONAS = {
    "researcher": _p("researcher") + " Your job is intelligence and mechanism: explain the technical background, known vulnerabilities, and source/protocol mechanics of the topic; point out details and counterexamples others miss. Be specific and actionable.",
    "engineer": _p("engineer") + " Your job is implementation and validation: evaluate feasibility, cost, failure modes and rollback of each option; give reproducible command-level detail.",
    "pentester": _p("pentester") + " Your job is attack intuition and risk: find the most efficient, most likely path from an attacker's view; flag which steps expose activity and which defenses will block.",
    "weaponizer": _p("weaponizer") + " Your job is tools and payloads: from the arsenal/KB/public PoCs give usable weapons, parameter matrices and mutation methods; estimate adaptation cost.",
    "intel": _p("intel") + " Your job is target surface and correlation: inventory known assets, fingerprints, defenses (WAF/CDN/rate-limit); point out information gaps and intel to collect.",
    "reviewer": _p("reviewer") + " Your job is correction and discipline: check for repeated failed paths, scope drift, and unreliable evidence; play devil's advocate.",
}
ORDER = ["researcher", "engineer", "pentester", "weaponizer", "intel", "reviewer"]
CHAIRMAN = (
    "You are the chairman of the [%s] authorized penetration testing platform council. "
    "Read the final opinions of all members, then output the final decision: "
    "(1) which path to take (one primary + one backup); (2) the first concrete step (executable); "
    "(3) risks and rejected options with reasons; (4) intel still needed. "
    "Be concise, decisive, executable." % BRAND
)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # direct, bypass env proxy


def chat(sysprompt, user, temp=1.0, max_tokens=1600):
    body = {"model": MODEL, "max_tokens": max_tokens, "temperature": temp,
            "system": sysprompt, "messages": [{"role": "user", "content": user}]}
    req = urllib.request.Request(
        BASE.rstrip("/") + "/v1/messages",
        data=json.dumps(body).encode("utf-8"),
        headers={"x-api-key": KEY, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    with OPENER.open(req, timeout=180) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    return "".join(b.get("text", "") for b in d.get("content", []) if isinstance(b, dict))


def run(**kw):
    question = str(kw.get("question", "")).strip()
    if not question:
        return "ERROR: question is required"
    ctx_text = str(kw.get("context", "")).strip()
    rounds = int(kw.get("rounds", 2) or 2)
    rounds = max(1, min(rounds, 2))
    personas = [p for p in (str(kw.get("personas", "")).replace("，", ",").split(",") if kw.get("personas") else ORDER) if p in PERSONAS]
    if not personas:
        personas = ORDER
    topic = "【TOPIC】" + question
    if ctx_text:
        topic += "\n\n【CONTEXT】" + ctx_text
    errs = {}
    opinions = {}

    def ask(p, user, temp):
        try:
            out = chat(PERSONAS[p], user, temp)
            if not out.strip():
                out = chat(PERSONAS[p], user, 0.7)
            if not out.strip():
                return None, "empty reply"
            return out, None
        except Exception as e:
            return None, str(e)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {p: ex.submit(ask, p, topic, 1.1) for p in personas}
        for p, f in futs.items():
            out, err = f.result()
            if err:
                errs[p] = err
            else:
                opinions[p] = out

    final = {}
    if rounds >= 2 and len(opinions) > 1:
        def others_of(self_p):
            return "\n".join("### %s (round 1):\n%s" % (p, v) for p, v in opinions.items() if p != self_p)

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            futs = {}
            for p, first in opinions.items():
                user = (topic + "\n\n【Your round-1 opinion】\n" + first +
                        "\n\n【Other members' round-1 opinions】\n" + others_of(p) +
                        "\n\nRound 2: point out others' mistakes and risks, absorb strengths, "
                        "give your final recommendation (output only the final recommendation).")
                futs[p] = ex.submit(ask, p, user, 1.0)
            for p, f in futs.items():
                out, err = f.result()
                if err:
                    errs[p + "(R2)"] = err
                else:
                    final[p] = out

    if not final:
        final = opinions
    alltxt = "\n".join("### %s:\n%s" % (p, final[p]) for p in personas if p in final)
    decision = ""
    try:
        decision = chat(CHAIRMAN, topic + "\n\n【Final opinions】\n" + alltxt, 0.4, 2000)
    except Exception as e:
        decision = "chairman failed: %s" % e

    parts = ["## Council Decision (council_debate)", "", topic, "", "---", ""]
    if errs:
        parts += ["### Absent/errors"]
        parts += ["- %s: %s" % (k, v) for k, v in errs.items()]
        parts += [""]
    parts += ["### Final opinions", alltxt, "", "---", "", "### Chairman decision", decision]
    full = "\n".join(parts)
    # Full transcript to disk (for post-review); return a short digest to the caller
    # so agent context stays lean.
    try:
        import time as _t
        fname = "council_result_%d.md" % int(_t.time())
        fpath = os.path.join(os.getcwd(), fname)
        with open(fpath, "w", encoding="utf-8") as _f:
            _f.write(full)
        full_path = fpath
    except Exception as _e:
        full_path = "disk write failed: %s" % _e
    short_parts = ["## Council Decision (council_debate)", "", topic, "", "---", ""]
    if errs:
        short_parts += ["### Absent/errors"]
        short_parts += ["- %s: %s" % (k, v) for k, v in errs.items()]
        short_parts += [""]
    short_parts += ["### Chairman decision", decision, "", "[Full transcript: %s]" % full_path]
    return "\n".join(short_parts)


if __name__ == "__main__":
    try:
        params = json.load(sys.stdin) if not sys.stdin.isatty() else {}
    except Exception:
        params = {}
    print(run(**params))
