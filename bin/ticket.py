#!/usr/bin/env python3
"""Tiny per-ticket state tracker for the ticket-run skill. Stdlib only.

One JSON file per ticket in <workspace_root>/tickets/KEY.json. workspace_root comes from
~/.claude/ticket-run/config.json (or the TICKET_RUN_CONFIG env var).

  ticket.py show KEY
  ticket.py set KEY field=value [field=value ...] [--note TEXT] [--by WHO]
  ticket.py note KEY TEXT
  ticket.py pr KEY REPO BRANCH URL [--state draft|open|merged|closed]
  ticket.py targets REPO
"""
import argparse
import datetime as dt
import json
import os
import sys

STATES = ["understanding", "understand_ready", "planning", "plan_ready", "approved", "coding", "verifying",
          "testing", "pr_draft", "blocked", "waiting_external"]


def config():
    path = os.path.expanduser(os.environ.get("TICKET_RUN_CONFIG", "~/.claude/ticket-run/config.json"))
    if not os.path.exists(path):
        sys.exit(f"config not found: {path} (copy config.example.json there and fill it in)")
    with open(path) as f:
        return json.load(f)


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def tpath(key):
    d = os.path.join(os.path.expanduser(config()["workspace_root"]), "tickets")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{key}.json")


def load(key):
    p = tpath(key)
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    return {"key": key, "status": None, "repos": [], "worktrees": [], "prs": [], "followups": [], "log": []}


def save(t):
    p = tpath(t["key"])
    tmp = p + ".tmp"
    with open(tmp, "w") as f:
        json.dump(t, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, p)


def log(t, msg):
    t.setdefault("log", []).append(f"{now()} {msg}")


def cmd_show(a):
    print(json.dumps(load(a.key), indent=2, ensure_ascii=False))


def cmd_set(a):
    t = load(a.key)
    changes = []
    for kv in a.pairs:
        if "=" not in kv:
            sys.exit(f"bad pair {kv!r}; use field=value")
        k, v = kv.split("=", 1)
        if k == "status" and v not in STATES:
            sys.exit(f"bad status {v!r}; one of {STATES}")
        if k == "followups":
            t.setdefault(k, []).append(v)
        else:
            try:
                t[k] = json.loads(v)
            except json.JSONDecodeError:
                t[k] = v
        changes.append(f"{k}={v}")
    log(t, f"{a.by}: " + ", ".join(changes) + (f" — {a.note}" if a.note else ""))
    save(t)
    print(f"{a.key}: " + ", ".join(changes))


def cmd_note(a):
    t = load(a.key)
    log(t, a.text)
    save(t)


def cmd_pr(a):
    t = load(a.key)
    prs = t.setdefault("prs", [])
    for p in prs:
        if p["repo"] == a.repo and p["branch"] == a.branch:
            p.update({"url": a.url, "state": a.state})
            break
    else:
        prs.append({"repo": a.repo, "branch": a.branch, "url": a.url, "state": a.state})
    log(t, f"PR {a.repo}->{a.branch} {a.state} {a.url}")
    save(t)
    print(f"{a.key}: PR {a.repo}->{a.branch} {a.state}")


def cmd_targets(a):
    targets = config().get("pr_targets", {})
    print(" ".join(targets.get(a.repo) or targets.get("_default") or ["develop"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("show"); x.add_argument("key"); x.set_defaults(f=cmd_show)
    x = sp.add_parser("set"); x.add_argument("key"); x.add_argument("pairs", nargs="+")
    x.add_argument("--note"); x.add_argument("--by", default="session"); x.set_defaults(f=cmd_set)
    x = sp.add_parser("note"); x.add_argument("key"); x.add_argument("text"); x.set_defaults(f=cmd_note)
    x = sp.add_parser("pr"); x.add_argument("key"); x.add_argument("repo"); x.add_argument("branch")
    x.add_argument("url"); x.add_argument("--state", default="draft"); x.set_defaults(f=cmd_pr)
    x = sp.add_parser("targets"); x.add_argument("repo"); x.set_defaults(f=cmd_targets)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
