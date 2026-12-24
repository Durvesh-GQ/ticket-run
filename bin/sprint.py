#!/usr/bin/env python3
"""Sprint state tool for /dev-start and /ticket-run. Stdlib only.

Configuration: ~/.config/ticket-run/config.json (or the file in $TICKET_RUN_CONFIG).
Copy skills/ticket-run/config.example.json there and fill it in. $SPRINT_HOME overrides
`sprint_home` from the config.

State lives in the sprint storage folder (`sprint_home`, a local git repository):
  sprint.json          sprint id, owner, ticket order. Only the main session writes it.
  tickets/<KEY>.json   one file per ticket. Only that ticket's session (or the main session
                       for post-PR states) writes it.
  devs/DEV-<N>.json    one development: several tickets the user picked (through /ops-intake) to
                       build together in one session. Its status, heartbeat, PRs and links are
                       copied to each member ticket on every write, so per-ticket views keep working.
Every write is committed to git, so the history shows who changed what and when.
Run `sprint.py init` once to create the storage.
"""
import argparse
import datetime as dt
import json
import os
import shlex
import shutil
import subprocess
import sys
import time

CONFIG_PATH = os.path.expanduser(os.environ.get("TICKET_RUN_CONFIG", "~/.config/ticket-run/config.json"))
WARP_APP = "/Applications/Warp.app"

STATES = [
    "dropped", "todo", "understanding", "ticket_ready", "understand_ready", "planning", "plan_ready", "approved", "coding", "verifying", "testing",
    "pr_draft", "reviewed", "merged", "uat_deploying", "argo_sync", "uat_testing", "uat_verified", "released", "done",
    "blocked", "waiting_external", "handoff",
]
# States in which a ticket session is running.
ACTIVE = {"understanding", "ticket_ready", "understand_ready", "planning", "plan_ready", "approved", "coding", "verifying", "testing"}
# States that count as finished for dependency checks.
FINISHED = {"merged", "uat_verified", "released", "done"}
# Fields a development copies to its member tickets on every write.
MIRROR = ("status", "heartbeat", "prs", "plan", "artifact", "explainer", "session", "workspace")
DEFAULT_TARGETS = ["develop", "main"]

# Filled by setup() from the config.
CFG = {}
ROOT = TICKETS = DEVS = WORK = LAUNCH = None


def setup():
    """Load the config and set the storage paths. Exit with a clear message when it is missing."""
    global CFG, ROOT, TICKETS, DEVS, WORK, LAUNCH
    if not os.path.isfile(CONFIG_PATH):
        sys.exit(f"No config at {CONFIG_PATH}.\n"
                 "Copy skills/ticket-run/config.example.json to that path (or set TICKET_RUN_CONFIG) "
                 "and fill in the placeholders.")
    try:
        with open(CONFIG_PATH) as f:
            CFG = json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read {CONFIG_PATH}: {e}")
    ROOT = os.path.expanduser(os.environ.get("SPRINT_HOME") or CFG.get("sprint_home") or "~/Projects/.sprint")
    TICKETS = os.path.join(ROOT, "tickets")
    DEVS = os.path.join(ROOT, "devs")
    WORK = os.path.join(ROOT, "work")
    LAUNCH = os.path.join(ROOT, "launch")


def jira_url(key):
    base = CFG.get("jira_browse_url") or ""
    return base + key if base else ""


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load(path):
    with open(path) as f:
        return json.load(f)


def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def commit(msg):
    subprocess.run(["git", "-C", ROOT, "add", "-A"], check=True, capture_output=True)
    r = subprocess.run(["git", "-C", ROOT, "commit", "-q", "-m", msg], capture_output=True, text=True)
    if r.returncode not in (0, 1):
        print(r.stderr, file=sys.stderr)


def sprint():
    path = os.path.join(ROOT, "sprint.json")
    if not os.path.isfile(path):
        sys.exit(f"No {path}. Run `sprint.py init` first.")
    return load(path)


def is_dev(key):
    return key.startswith("DEV-")


def tpath(key):
    return os.path.join(DEVS if is_dev(key) else TICKETS, f"{key}.json")


def ticket(key):
    """A ticket, or a development when key is DEV-<N>."""
    p = tpath(key)
    if not os.path.exists(p):
        sys.exit(f"unknown {'development' if is_dev(key) else 'ticket'} {key}")
    return load(p)


def all_devs():
    if not os.path.isdir(DEVS):
        return []
    return [load(os.path.join(DEVS, f)) for f in sorted(os.listdir(DEVS)) if f.endswith(".json")]


def save_unit(t):
    """Save a ticket or a development; a development also copies MIRROR fields to its tickets."""
    save(tpath(t["key"]), t)
    if not is_dev(t["key"]):
        return
    for k in t["tickets"]:
        member = ticket(k)
        before = member.get("status")
        for f in MIRROR:
            if f in t:
                member[f] = t[f]
        member["dev"] = t["key"]
        if member.get("status") != before:
            log(member, f"{t['key']}: status={member['status']}")
        save(tpath(k), member)


def all_tickets():
    s = sprint()
    return [ticket(k) for k in s["order"]]


def owner():
    return sprint().get("owner", {}).get("name")


def is_mine(t):
    """A ticket is the owner's only if Jira says so. A missing assignee is not proof of ownership.
    A development is the owner's when every member ticket is."""
    if is_dev(t["key"]):
        return all(is_mine(ticket(k)) for k in t["tickets"])
    return bool(owner()) and t.get("assignee") == owner()


def units():
    """What holds a session: each development, plus each ticket that is in no development."""
    return all_devs() + [t for t in all_tickets() if not t.get("dev")]


def log(t, msg):
    t.setdefault("log", []).append(f"{now()} {msg}")


# ---------------------------------------------------------------- commands

def cmd_init(a):
    """Create the sprint storage: folders, a git repository and a placeholder sprint.json."""
    for d in (ROOT, TICKETS, DEVS, WORK, LAUNCH):
        os.makedirs(d, exist_ok=True)
    if not os.path.isdir(os.path.join(ROOT, ".git")):
        subprocess.run(["git", "init", "-q", ROOT], check=True)
    ignore = os.path.join(ROOT, ".gitignore")
    if not os.path.exists(ignore):
        with open(ignore, "w") as f:
            f.write("work/\nlaunch/\n.skill-contract/\n")
    path = os.path.join(ROOT, "sprint.json")
    if os.path.exists(path):
        print(f"{path} exists; left as it is")
    else:
        save(path, {"name": "Sprint 1", "sprint_id": 0, "board_id": 0, "jira_cloud": "your-jira-cloud-id",
                    "ask_before_launch": True, "uat_deploys": "user only", "order": [],
                    "owner": {"name": "Your Jira display name", "account_id": "your-jira-account-id"}})
        print(f"wrote {path}: replace the placeholder values")
    commit("init sprint storage")
    print(f"sprint storage ready at {ROOT}")


def cmd_status(a):
    s = sprint()
    every = all_tickets()
    rows = every if a.all else [t for t in every if is_mine(t)]
    print(f"{s['name']} (sprint {s['sprint_id']}) · owner {owner()}")
    print(f"{'#':>2} {'KEY':9} {'DEV':7} {'STATE':16} {'SP':>3} {'DEPENDS':16} {'PRs':>4} {'HEARTBEAT':19} TITLE")
    for i, t in enumerate(rows, 1):
        mark = "" if is_mine(t) else f"  [assigned: {t.get('assignee') or 'unknown'}]"
        prs = t.get("prs", [])
        open_prs = sum(1 for p in prs if p.get("url"))
        hb = (t.get("heartbeat") or "")[:19]
        print(f"{i:>2} {t['key']:9} {t.get('dev') or '-':7} {t['status']:16} {str(t.get('sp', '')):>3} "
              f"{','.join(t.get('depends_on', [])) or '-':16} {open_prs:>4} {hb:19} {t['title'][:60]}{mark}")
    hidden = len(every) - len(rows)
    if hidden:
        print(f"\n({hidden} tickets assigned to other people are hidden; use --all to see them)")
    counts = {}
    for t in rows:
        counts[t["status"]] = counts.get(t["status"], 0) + 1
    print("\n" + " · ".join(f"{k}: {v}" for k, v in counts.items()))


def cmd_show(a):
    print(json.dumps(ticket(a.key), indent=2, ensure_ascii=False))


def blockers(t, by_key, active_touches):
    why = []
    for d in t.get("depends_on", []):
        dep = by_key.get(d)
        if dep is None:
            continue  # outside this sprint; the ticket notes say so
        if dep["status"] not in FINISHED:
            why.append(f"waits for {d} ({dep['status']})")
    clash = set(t.get("touches", [])) & active_touches
    if clash:
        why.append("same code area as a running ticket: " + ",".join(sorted(clash)))
    return why


def cmd_next(a):
    rows = all_tickets()
    by_key = {t["key"]: t for t in rows}
    active = [u for u in units() if u["status"] in ACTIVE]
    active_touches = {x for t in rows if t["status"] in ACTIVE for x in t.get("touches", [])}
    print(f"running: {len(active)} (no parallel limit)")
    for t in rows:
        if t["status"] != "todo" or t.get("dev"):
            continue
        if not is_mine(t):
            continue  # never offer a ticket assigned to someone else
        why = blockers(t, by_key, active_touches)
        if why:
            print(f"  skip  {t['key']}: {'; '.join(why)}")
            continue
        print(f"  READY {t['key']}: {t['title']}")
        active_touches |= set(t.get("touches", []))


def cmd_set(a):
    t = ticket(a.key)
    changes = []
    for kv in a.pairs:
        if "=" not in kv:
            sys.exit(f"bad pair {kv!r}; use field=value")
        k, v = kv.split("=", 1)
        if k == "status" and v not in STATES:
            sys.exit(f"bad status {v!r}; one of {STATES}")
        if k in ("followups",):
            t.setdefault(k, []).append(v)
        else:
            try:
                t[k] = json.loads(v)
            except json.JSONDecodeError:
                t[k] = v
        changes.append(f"{k}={v}")
    t["heartbeat"] = now()
    log(t, (a.by or "session") + ": " + ", ".join(changes) + (f" — {a.note}" if a.note else ""))
    save_unit(t)
    commit(f"{a.key}: " + ", ".join(changes))
    print(f"{a.key}: " + ", ".join(changes))


def cmd_note(a):
    t = ticket(a.key)
    t["heartbeat"] = now()
    log(t, a.text)
    save_unit(t)
    commit(f"{a.key}: note")


def cmd_heartbeat(a):
    t = ticket(a.key)
    t["heartbeat"] = now()
    save_unit(t)  # no commit: heartbeats are frequent and carry no history value


def cmd_pr(a):
    t = ticket(a.key)
    prs = t.setdefault("prs", [])
    for p in prs:
        if p["repo"] == a.repo and p["branch"] == a.branch:
            p.update({"url": a.url, "state": a.state})
            break
    else:
        prs.append({"repo": a.repo, "branch": a.branch, "url": a.url, "state": a.state})
    t["heartbeat"] = now()
    log(t, f"PR {a.repo}→{a.branch} {a.state} {a.url}")
    save_unit(t)
    commit(f"{a.key}: PR {a.repo}→{a.branch} {a.state}")
    print(f"{a.key}: PR {a.repo}→{a.branch} {a.state}")


def cmd_stale(a):
    limit = dt.timedelta(minutes=a.minutes or int(CFG.get("stale_minutes", 45)))
    found = False
    for t in units():
        if t["status"] not in ACTIVE:
            continue
        hb = t.get("heartbeat")
        age = dt.datetime.now().astimezone() - dt.datetime.fromisoformat(hb) if hb else None
        if age is None or age > limit:
            found = True
            mins = int(age.total_seconds() // 60) if age else "never"
            print(f"STALE {t['key']} ({t['status']}): last heartbeat {mins} min ago · session {t.get('session') or '-'}")
    if not found:
        print("no stale sessions")


def cmd_targets(a):
    """Branches a repo needs PRs for, from `pr_targets` in the config."""
    targets = CFG.get("pr_targets") or {}
    print(" ".join(targets.get(a.repo) or targets.get("_default") or DEFAULT_TARGETS))


def cmd_add(a):
    """Add a Jira ticket the user picked that the storage does not hold yet (main session only)."""
    if os.path.exists(tpath(a.key)):
        sys.exit(f"{a.key} is already in the storage")
    t = {"key": a.key, "title": a.title, "jira": jira_url(a.key),
         "status": "todo", "assignee": a.assignee, "repos": a.repos or [], "touches": [],
         "depends_on": [], "notes": a.notes or "", "heartbeat": None}
    log(t, "main: added (picked through /ops-intake)")
    save(tpath(a.key), t)
    s = sprint()
    if a.key not in s["order"]:
        s["order"].append(a.key)
        save(os.path.join(ROOT, "sprint.json"), s)
    commit(f"{a.key}: added")
    print(f"{a.key}: added")


def cmd_dev_new(a):
    """Group the tickets the user picked into one development (DEV-<N>)."""
    members = [ticket(k) for k in a.keys]
    for t in members:
        if not is_mine(t):
            sys.exit(f"refuse: {t['key']} is assigned to {t.get('assignee') or 'unknown'}, not {owner()}.")
        if t.get("dev"):
            d = ticket(t["dev"])
            if d["status"] not in FINISHED | {"dropped"}:
                sys.exit(f"refuse: {t['key']} is already in {d['key']} ({d['status']}).")
        if t["status"] in FINISHED:
            sys.exit(f"refuse: {t['key']} is already {t['status']}.")
    os.makedirs(DEVS, exist_ok=True)
    n = 1 + max([int(d["key"].split("-")[1]) for d in all_devs()] or [0])
    key = f"DEV-{n}"
    keys = [t["key"] for t in members]
    union = lambda f: sorted({x for t in members for x in t.get(f, [])})
    d = {"key": key, "title": a.title or " + ".join(t["title"][:40] for t in members),
         "tickets": keys, "status": "todo", "repos": union("repos"), "touches": union("touches"),
         "depends_on": [x for x in union("depends_on") if x not in keys],
         "intake_items": a.intake or [], "created": now(), "heartbeat": None}
    if a.label:
        d["label"] = a.label
    log(d, f"main: created from {', '.join(keys)} (picked by the user through /ops-intake)")
    save_unit(d)
    commit(f"{key}: development of {', '.join(keys)}")
    print(f"{key}: {', '.join(keys)}")


def cmd_dev_list(a):
    for d in all_devs():
        print(f"{d['key']:7} {d['status']:16} {','.join(d['tickets']):30} {d['title'][:60]}")


def warp_launch(key, ws, cmd):
    """Run cmd in a new tab of the front Warp window; fall back to a new Warp window."""
    os.makedirs(LAUNCH, exist_ok=True)
    script = os.path.join(LAUNCH, f"{key}.sh")
    with open(script, "w") as f:
        f.write(f"#!/bin/zsh\n{cmd}\n")
    # A Warp tab cannot be given a command. The sprint hook in ~/.zshrc (see README) runs
    # launch/KEY.sh in the first shell that opens in the workspace, so opening a tab there is enough.
    for kind, where in (("new_tab", "a new tab in the front Warp window"), ("new_window", "a new Warp window")):
        subprocess.run(["open", f"warp://action/{kind}?path={ws}"], check=True)
        for _ in range(12):
            if not os.path.exists(script):
                return f"{where} ({ws})"
            time.sleep(0.5)
    os.remove(script)
    sys.exit(f"{key}: no Warp shell ran {script}. Is the sprint hook in ~/.zshrc? "
             f"Run it by hand: zsh -c {shlex.quote(cmd)}")


def tab_title(t, label=None):
    """Name people see on the tab and in Claude's session list: 'PROJ-123 · Add the refund rep…'."""
    text = label or t.get("label") or t.get("title") or ""
    if len(text) > 32:
        text = text[:31].rstrip() + "…"
    return f"{t['key']} · {text}" if text else t["key"]


def session_cmd(key, ws, prompt, resume=None, title=None):
    """Shell command that starts (or resumes) the ticket's Claude session in its workspace."""
    settings = os.path.join(ROOT, "ticket-settings.json")
    # The main session's CLAUDE* variables (CLAUDECODE, CLAUDE_CODE_CHILD_SESSION, its session id
    # and messaging socket) leak into the new terminal. With them set, the ticket session starts as
    # a hidden child of the main session: transcript saving is off and it cannot be resumed.
    unset = "for v in $(env | sed -n 's/^\\(CLAUDE[A-Z_]*\\)=.*/\\1/p'); do unset $v; done"
    res = f"--resume {resume} " if resume else ""
    # `--add-dir` takes several directories, so without `--` it swallows the prompt as one more
    # directory and the session starts idle.
    title = title or key
    # Ticket sessions run with all permissions allowed; the optional ticket-settings.json deny list
    # still blocks the dangerous commands (see bin/ticket-settings.example.json).
    # Claude Code sets the tab title itself; turn that off and set the readable title once.
    # The name must start with "KEY " so running() still finds the process.
    name = (f"export CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1; "
            f"printf '\\033]0;%s\\007' {shlex.quote(title)}")
    extra = f"--settings {shlex.quote(settings)} " if os.path.isfile(settings) else ""
    return (f"{unset}; {name}; cd {shlex.quote(ws)} && claude --dangerously-skip-permissions {res}-n {shlex.quote(title)} "
            f"{extra}--add-dir {shlex.quote(ROOT)}"
            + (f" -- {shlex.quote(prompt)}" if prompt else ""))


def open_terminal(key, ws, cmd):
    """Run cmd in a new Warp tab (or tmux window, or Terminal window). Return where it runs.
    The config key `terminal` picks one: auto (default), warp, tmux or terminal."""
    choice = (CFG.get("terminal") or "auto").lower()
    if choice == "warp" or (choice == "auto" and os.path.isdir(WARP_APP)):
        return warp_launch(key, ws, cmd)
    if choice == "tmux" or (choice == "auto" and shutil.which("tmux")):
        if subprocess.run(["tmux", "has-session", "-t", "sprint"], capture_output=True).returncode != 0:
            subprocess.run(["tmux", "new-session", "-d", "-s", "sprint", "-n", "main"], check=True)
        subprocess.run(["tmux", "new-window", "-t", "sprint", "-n", key, cmd], check=True)
        return f"tmux session 'sprint', window '{key}'  (attach: tmux attach -t sprint)"
    script = f'tell application "Terminal" to do script {json.dumps(cmd)}'
    subprocess.run(["osascript", "-e", script, "-e",
                    'tell application "Terminal" to activate'], check=True, capture_output=True)
    return f"a new Terminal window titled by session name '{key}'"


def latest_transcript(ws):
    """Session id of the newest Claude transcript for a workspace, or None."""
    d = os.path.expanduser("~/.claude/projects/" + "".join(c if c.isalnum() else "-" for c in ws))
    files = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".jsonl")] if os.path.isdir(d) else []
    return os.path.basename(max(files, key=os.path.getmtime))[:-6] if files else None


def running(key):
    """True if a Claude process for this ticket is alive."""
    return subprocess.run(["pgrep", "-f", f"claude .*-n {key} "], capture_output=True).returncode == 0


def cmd_resume(a):
    """Reopen a dead ticket session (newest transcript of its workspace) in a new terminal tab."""
    t = ticket(a.key)
    if not is_mine(t):
        sys.exit(f"refuse: {a.key} is assigned to {t.get('assignee') or 'unknown'}, not {owner()}.")
    if running(a.key):
        sys.exit(f"{a.key}: a session is still running. Open its tab instead.")
    ws = os.path.join(WORK, a.key)
    sid = a.session or latest_transcript(ws)
    if not sid:
        sys.exit(f"{a.key}: no transcript in {ws}. Use launch instead.")
    prompt = None if a.no_prompt else (f"Continue /ticket-run {a.key} from where you stopped."
                                       + (f" {a.extra}" if a.extra else ""))
    cmd = session_cmd(a.key, ws, prompt, resume=sid, title=tab_title(t, a.label))
    if a.dry_run:
        print(cmd)
        return
    if launch_mode(a) == "here":
        print(f"{a.key}: run this in a terminal to reopen the session:\n{cmd}")
        return
    where = open_terminal(a.key, ws, cmd)
    t["heartbeat"] = now()
    log(t, f"main: resumed session {sid} in {where}")
    save_unit(t)
    commit(f"{a.key}: resumed")
    print(f"{a.key}: resumed {sid} in {where}")


def launch_mode(a):
    """'here' (default): the current session goes on. 'tab': open a new terminal tab (config `launch`)."""
    if getattr(a, "tab", False):
        return "tab"
    if getattr(a, "here", False):
        return "here"
    return "tab" if (CFG.get("launch") or "here").lower() == "tab" else "here"


def cmd_launch(a):
    """Create the ticket workspace and start its session: here (default) or in a new terminal tab."""
    t = ticket(a.key)
    if not is_mine(t):
        sys.exit(f"refuse: {a.key} is assigned to {t.get('assignee') or 'unknown'}, not {owner()}. "
                 "Sync assignees from Jira first.")
    if running(a.key):
        sys.exit(f"{a.key}: a session is already running. Use its tab, or resume it if it died.")
    if not is_dev(a.key) and t.get("dev"):
        sys.exit(f"{a.key} belongs to {t['dev']}: launch {t['dev']} instead.")
    ws = os.path.join(WORK, a.key)
    os.makedirs(ws, exist_ok=True)
    prompt = (None if a.no_prompt else a.prompt if a.prompt
              else f"/ticket-run {a.key}" + (f" — {a.extra}" if a.extra else ""))
    if a.label:
        t["label"] = a.label
    cmd = session_cmd(a.key, ws, prompt, title=tab_title(t, a.label))
    if a.dry_run:
        print(cmd)
        return
    here = launch_mode(a) == "here"
    where = "this session" if here else open_terminal(a.key, ws, cmd)
    t["session"] = a.key
    t["workspace"] = ws
    if not a.no_prompt and not a.prompt:
        t["status"] = "understanding"
    t["heartbeat"] = now()
    log(t, f"main: launched {'empty ' if a.no_prompt else ''}session in {where}")
    save_unit(t)
    commit(f"{a.key}: launched")
    if here:
        print(f"{a.key}: workspace ready at {ws}. Continue in this session: run /ticket-run {a.key} now.")
    else:
        print(f"{a.key}: launched in {where}")


def main():
    p = argparse.ArgumentParser(prog="sprint", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init", help="create the sprint storage (folders, git, sprint.json)").set_defaults(f=cmd_init)
    x = sp.add_parser("status"); x.add_argument("--all", action="store_true"); x.set_defaults(f=cmd_status)
    x = sp.add_parser("show"); x.add_argument("key"); x.set_defaults(f=cmd_show)
    sp.add_parser("next").set_defaults(f=cmd_next)
    x = sp.add_parser("set"); x.add_argument("key"); x.add_argument("pairs", nargs="+")
    x.add_argument("--note"); x.add_argument("--by"); x.set_defaults(f=cmd_set)
    x = sp.add_parser("note"); x.add_argument("key"); x.add_argument("text"); x.set_defaults(f=cmd_note)
    x = sp.add_parser("heartbeat"); x.add_argument("key"); x.set_defaults(f=cmd_heartbeat)
    x = sp.add_parser("pr"); x.add_argument("key"); x.add_argument("repo"); x.add_argument("branch")
    x.add_argument("url"); x.add_argument("--state", default="draft"); x.set_defaults(f=cmd_pr)
    x = sp.add_parser("stale"); x.add_argument("--minutes", type=int, help="default: stale_minutes in the config")
    x.set_defaults(f=cmd_stale)
    x = sp.add_parser("add", help="add a picked Jira ticket the storage does not hold")
    x.add_argument("key"); x.add_argument("--title", required=True); x.add_argument("--assignee", required=True)
    x.add_argument("--repos", nargs="*"); x.add_argument("--notes"); x.set_defaults(f=cmd_add)
    x = sp.add_parser("dev-new", help="group picked tickets into one development")
    x.add_argument("keys", nargs="+"); x.add_argument("--title"); x.add_argument("--label")
    x.add_argument("--intake", nargs="*", help="the /ops-intake item ids these tickets came from")
    x.set_defaults(f=cmd_dev_new)
    sp.add_parser("dev-list").set_defaults(f=cmd_dev_list)
    x = sp.add_parser("targets"); x.add_argument("repo"); x.set_defaults(f=cmd_targets)
    x = sp.add_parser("launch"); x.add_argument("key"); x.add_argument("--dry-run", action="store_true")
    x.add_argument("--extra", help="text added after /ticket-run KEY in the first prompt")
    x.add_argument("--label", help="short name for the tab (default: the ticket title, cut to 32 characters)")
    x.add_argument("--no-prompt", action="store_true", help="open Claude with no first prompt; the user types it")
    x.add_argument("--prompt", help="first prompt instead of /ticket-run KEY (the user drives the session)")
    x.add_argument("--here", action="store_true", help="make the workspace only; the current session runs /ticket-run")
    x.add_argument("--tab", action="store_true", help="open a new terminal tab (Warp, tmux or Terminal)")
    x.set_defaults(f=cmd_launch)
    x = sp.add_parser("resume"); x.add_argument("key"); x.add_argument("--session")
    x.add_argument("--dry-run", action="store_true")
    x.add_argument("--extra", help="text added to the resume prompt")
    x.add_argument("--label", help="short name for the tab")
    x.add_argument("--no-prompt", action="store_true", help="reopen the conversation and wait for the user")
    x.add_argument("--here", action="store_true", help="print the resume command instead of opening a tab")
    x.add_argument("--tab", action="store_true", help="open a new terminal tab")
    x.set_defaults(f=cmd_resume)
    a = p.parse_args()
    setup()
    a.f(a)


if __name__ == "__main__":
    main()
