#!/usr/bin/env python3
"""Live check of the ledger decider backend: auth via GET /models, then one two-question Noul call.
Usage: TYPESAFE_API_KEY=... python3 docs/jev_check.py   (reads base_url/model from ~/.config/ledger/config.toml)"""
import json, os, sys, time, tomllib, urllib.request, urllib.error

cfg = tomllib.load(open(os.path.expanduser("~/.config/ledger/config.toml"), "rb"))["decider"]
key = os.environ.get(cfg["api_key_env"]) or sys.exit("%s is not set" % cfg["api_key_env"])
hdr = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}

def call(method, path, body=None):
    req = urllib.request.Request(cfg["base_url"] + path, method=method, headers=hdr,
                                 data=json.dumps(body).encode() if body else None)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.load(r), round((time.time() - t) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300], round((time.time() - t) * 1000)

st, body, ms = call("GET", "/models")
print("GET /models ->", st, ms, "ms")
print(json.dumps(body, indent=1)[:600] if st == 200 else body)
if st != 200:
    sys.exit(1)

line = ("- 2026-10-09 [form] DECIDED: a stdlib Python CLI does every mechanical check, hooks call it, "
        "skills call it, plugin packaging last -- over: skill-only rewrite of updoc; MCP server")
def q(prompt):
    return {"type": "noul",
            "instructions": {"ledger_line": line, "prompt": prompt,
                             "question": "Would acting on `prompt` be constrained by the decision in `ledger_line`?"},
            "criteria": {"true": "the prompt touches the subject the decision settled",
                         "false": "the prompt is about something the decision does not cover"}}
st, body, ms = call("POST", "/systemone", {"state": "ledger surface check", "model": cfg["model"],
                    "questions": {"mcp": q("How about an MCP server?"),
                                  "weather": q("What is the weather in Oakland?")}})
print("POST /systemone ->", st, ms, "ms")
print(json.dumps(body, indent=1) if st == 200 else body)
sys.exit(0 if st == 200 else 1)
