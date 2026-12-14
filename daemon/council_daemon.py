#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""council_daemon.py — persistent council ("staff advisory group") for autonomous pentest platforms.

Trigger-based: watches task activity in Postgres; on new activity, runs a SHORT 6-persona
debate + chairman synthesis and posts a "council briefing" to the platform's war-room,
then pushes it into the task's main session to wake the planner. Workers never block:
the briefing flows into their next decision round.

All secrets come from the environment / config files — nothing is hardcoded.
"""
import json
import os
import subprocess
import time
import urllib.request
import concurrent.futures

CFG_FILE = os.environ.get("COUNCIL_DAEMON_CONFIG", "./council_daemon.json")
PROFILE_PATH = os.environ.get("COUNCIL_PROFILE", "./council_profile.json")
STATE_FILE = os.environ.get("COUNCIL_DAEMON_STATE", "./council_daemon.state")

LLM = json.load(open(PROFILE_PATH, encoding="utf-8"))
KEY, BASE, MODEL = LLM["api_key"], LLM["base_url"], LLM["model"]
BRAND = LLM.get("brand", "AuthorizedPenTest")

# Platform/DB access — all from environment.
PLATFORM_URL = os.environ.get("PLATFORM_URL", "http://127.0.0.1:8000")
PLATFORM_USER = os.environ.get("PLATFORM_USER", "")
PLATFORM_PASS = os.environ.get("PLATFORM_PASS", "")
PG_ENV = {
    "PGHOST": os.environ.get("PGHOST", "127.0.0.1"),
    "PGPORT": os.environ.get("PGPORT", "5432"),
    "PGUSER": os.environ.get("PGUSER", ""),
    "PGPASSWORD": os.environ.get("PGPASSWORD", ""),
    "PGDATABASE": os.environ.get("PGDATABASE", ""),
}
PG_CONN = " ".join("%s=%s" % (k, v) for k, v in PG_ENV.items() if v)

PERSONAS = {
    "researcher": "You are the researcher in the [%s] staff advisory group. Output <=200 words: your technical judgment on the current situation + the one detail that matters most. No preamble." % BRAND,
    "engineer": "You are the engineer in the [%s] staff advisory group. Output <=200 words: the next concrete action (executable) + its cost and failure mode. No preamble." % BRAND,
    "pentester": "You are the pentester in the [%s] staff advisory group. Output <=200 words: the most promising attack path + what will expose activity or get blocked. No preamble." % BRAND,
    "weaponizer": "You are the weaponizer in the [%s] staff advisory group. Output <=200 words: usable payloads/weapons for the current scene + adaptation notes. No preamble." % BRAND,
    "intel": "You are the intel officer in the [%s] staff advisory group. Output <=200 words: current intel gaps + what to collect, ordered by value. No preamble." % BRAND,
    "reviewer": "You are the reviewer in the [%s] staff advisory group. Output <=200 words: what is being repeated / drifting / unverified, and which line to drop. No preamble." % BRAND,
}
ORDER = ["researcher", "engineer", "pentester", "weaponizer", "intel", "reviewer"]
CHAIRMAN = ("You are the chairman of the [%s] staff advisory group. Read all member opinions, "
            "output <=300 words council briefing: (1) situation in one sentence; "
            "(2) next-step recommendation (executable); (3) warnings / lines to drop. "
            "No title." % BRAND)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def chat(sysprompt, user, temp=1.0, max_tokens=500):
    body = {"model": MODEL, "max_tokens": max_tokens, "temperature": temp,
            "system": sysprompt, "messages": [{"role": "user", "content": user}]}
    req = urllib.request.Request(
        BASE.rstrip("/") + "/v1/messages",
        data=json.dumps(body).encode("utf-8"),
        headers={"x-api-key": KEY, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    with OPENER.open(req, timeout=90) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    return "".join(b.get("text", "") for b in d.get("content", []) if isinstance(b, dict))


def pg(sql):
    env = dict(os.environ)
    env.update(PG_ENV)
    out = subprocess.run(["psql", "-tAc", sql], capture_output=True, text=True, env=env, timeout=30)
    return out.stdout.strip()


def run_council(task_id, task_name, ctx_lines):
    topic = ("[Staff advisory group] Target %s (task %s) latest activity:\n\n" % (task_name, task_id))
    topic += "\n".join("- " + l[:280] for l in ctx_lines[-10:])
    opinions = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {p: ex.submit(chat, PERSONAS[p], topic, 1.0, 420) for p in ORDER}
        for p, f in futs.items():
            try:
                out = f.result().strip()
                if out:
                    opinions[p] = out
            except Exception as e:
                print("persona %s err: %s" % (p, e))
    if not opinions:
        return None
    alltxt = "\n".join("### %s: %s" % (p, v) for p, v in opinions.items())
    try:
        decision = chat(CHAIRMAN, topic + "\n\n[Member opinions]\n" + alltxt, 0.5, 500).strip()
    except Exception as e:
        decision = "chairman failed: %s" % e
    return decision, opinions


def post_war_room(task_id, text):
    payload = json.dumps({"text": text, "mode": "council-v2"}, ensure_ascii=False)
    sql = ("INSERT INTO war_room (agent_key, kind, topic, payload, ref_id, ttl_seconds, expires_at) "
           "VALUES ('council_daemon','working','[Council briefing] task %s','%s'::jsonb,0,21600, now() + interval '6 hours')"
           % (task_id, payload.replace("'", "''")))
    pg(sql)


def push_chat(task_id, text):
    """Push the briefing into the task's main session to wake the planner."""
    if not (PLATFORM_USER and PLATFORM_PASS):
        return False
    try:
        body = json.dumps({"username": PLATFORM_USER, "password": PLATFORM_PASS}).encode()
        req = urllib.request.Request(PLATFORM_URL + "/api/auth/login",
                                     data=body, headers={"Content-Type": "application/json"})
        with OPENER.open(req, timeout=10) as r:
            d = json.loads(r.read().decode())
            tok = d.get("access_token") or d.get("token")
        msg = json.dumps({"message": "[Council briefing] " + text[:800]}, ensure_ascii=False).encode()
        req2 = urllib.request.Request(PLATFORM_URL + "/api/chat?task=%s" % task_id,
                                      data=msg,
                                      headers={"Authorization": "Bearer " + tok,
                                               "Content-Type": "application/json"})
        with OPENER.open(req2, timeout=15) as r2:
            r2.read()
        return True
    except Exception as e:
        print("push_chat err:", e)
        return False


def main():
    cfg = json.load(open(CFG_FILE, encoding="utf-8"))
    interval = int(cfg.get("min_interval_s", 120))
    poll_s = int(cfg.get("poll_s", 5))
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            state = json.load(open(STATE_FILE, encoding="utf-8"))
        except Exception:
            state = {}
    print("council-daemon start, tasks:", cfg.get("tasks"))
    while True:
        try:
            for t in cfg.get("tasks", []):
                t = str(t)
                row = pg("SELECT exploration_id, left(name,50) FROM tasks WHERE id=%s;" % t)
                if not row:
                    continue
                parts = row.split("|")
                eid, name = parts[0].strip(), parts[1].strip()
                last_id = int(state.get(t, 0))
                cur = pg("SELECT max(id) FROM activity WHERE exploration_id=%s;" % eid)
                if not cur:
                    continue
                cur_id = int(cur)
                if cur_id <= last_id:
                    continue
                new = pg("SELECT left(coalesce(summary,detail,''),260) FROM activity WHERE exploration_id=%s AND id>%s "
                         "AND kind IN ('text','tool_use') AND id>%s-80 ORDER BY id DESC LIMIT 12;" % (eid, last_id, cur_id))
                lines = [x for x in new.split("\n") if x.strip()] if new else []
                if not lines:
                    state[t] = cur_id
                    continue
                last_c = state.get(t + "_council", 0)
                if time.time() - last_c < interval:
                    state[t] = cur_id
                    continue
                decision, opinions = run_council(t, name, lines)
                if decision:
                    post_war_room(t, decision)
                    pushed = push_chat(t, decision)
                    print("[%s] task %s briefing posted (%d chars, %d personas, push=%s)" %
                          (time.strftime("%H:%M:%S"), t, len(decision), len(opinions), pushed))
                state[t] = cur_id
                state[t + "_council"] = time.time()
            json.dump(state, open(STATE_FILE, "w", encoding="utf-8"))
        except Exception as e:
            print("loop err:", e)
        time.sleep(poll_s)


if __name__ == "__main__":
    main()
