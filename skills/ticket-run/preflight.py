#!/usr/bin/env python3
"""Prerequisite check for /ticket-run. Stdlib only. Reads and connects; changes nothing.

  preflight.py --key DEV-N|PROJ-123 [--repos a,b] [--stage start|local|uat|all] [--quiet]

Configuration: ~/.config/ticket-run/config.json (or the file in $TICKET_RUN_CONFIG). Copy
config.example.json from this folder there and fill it in.

Stages (each includes the ones before it in this list only when --stage all):
  start  config, tools, GitHub auth and repo access, commit signing, knowledge files, skills and
         commands on disk, state file, PROD read-only DB reachable (SELECT 1)
  local  Docker daemon, local DB image, schema source, disk space   (before Step 5b)
  uat    test-environment DB reachable (often needs a VPN, K11)  (before Step 7)

Prints one line per check: PASS, WARN or FAIL, with a fix for each one that is not PASS, then
PREFLIGHT: PASS|WARN|FAIL. Exit 1 on any FAIL. MCP servers (Atlassian, code graph, logs, CI)
cannot be checked from a script: the session checks them itself (ticket-run Step 0).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.expanduser(os.environ.get("TICKET_RUN_CONFIG", "~/.config/ticket-run/config.json"))

DEFAULTS = {
    "state_home": "~/.ticket-run",
    "repos_root": "~/Projects",
    "knowledge_dir": "~/.claude/ticket-run",
    "skills_dir": "~/.claude/skills",
    "commands_dir": "~/.claude/commands",
    "github_org": "",
    "integration_branch": "develop",
    "db": {"prod": {"kind": "none"}, "test": {"kind": "none"}, "schema": "none", "local_image": "none"},
    "dbmap": {"repo": "~/Projects/dbmap", "ref": "origin/main"},
    "preflight": {
        "tools": ["git", "gh", "jq", "curl", "code-review-graph"],
        "skills": [],
        "commands": [],
        "require_commit_signing": False,
        "min_free_gb": 10,
    },
}
KNOWLEDGE_FILES = ["STANDARDS.md", "ENVIRONMENT.md", "DECISIONS.md"]
SKILL_FILES = ["SKILL.md", "dbmap_ddl.py"]

results = []
QUIET = "--quiet" in sys.argv  # print only WARN and FAIL lines, plus the verdict
CFG = dict(DEFAULTS)


def path_of(key):
    if key == "state_home":
        return os.path.expanduser(os.environ.get("SPRINT_HOME") or CFG.get("state_home")
                                  or CFG.get("sprint_home") or DEFAULTS["state_home"])
    return os.path.expanduser(CFG.get(key) or DEFAULTS[key])


def report(status, name, detail="", fix=""):
    results.append(status)
    if QUIET and status == "PASS":
        return
    line = f"{status:4}  {name}"
    if detail:
        line += f" — {detail}"
    if fix and status != "PASS":
        line += f"\n      fix: {fix}"
    print(line)


def run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    except FileNotFoundError:
        return 127, "not installed"


def first_line(text):
    return text.splitlines()[0][:120] if text else ""


def load_config():
    """Merge the user's config over DEFAULTS. Return False when it is missing or broken."""
    global CFG
    if not os.path.isfile(CONFIG_PATH):
        report("FAIL", "config", f"{CONFIG_PATH} missing",
               f"cp {os.path.join(HERE, 'config.example.json')} {CONFIG_PATH} and fill in the placeholders")
        return False
    try:
        with open(CONFIG_PATH) as f:
            user = json.load(f)
    except (OSError, ValueError) as e:
        report("FAIL", "config", f"{CONFIG_PATH}: {e}", "fix the JSON")
        return False
    CFG = {**DEFAULTS, **user, "preflight": {**DEFAULTS["preflight"], **user.get("preflight", {})},
           "dbmap": {**DEFAULTS["dbmap"], **user.get("dbmap", {})},
           "db": {**DEFAULTS["db"], **user.get("db", {})}}
    report("PASS", "config", CONFIG_PATH)
    return True


def check_start(key, repos):
    pf = CFG["preflight"]
    state_home, repos_root = path_of("state_home"), path_of("repos_root")
    org = CFG.get("github_org") or ""
    integration = CFG.get("integration_branch") or "develop"

    if sys.version_info < (3, 10):
        report("FAIL", "python", sys.version.split()[0], "install Python 3.10 or newer")
    else:
        report("PASS", "python", sys.version.split()[0])

    tools = list(pf["tools"])
    if (CFG["db"].get("local_image") or "none") != "none":
        tools.append("docker")
    for which in ("prod", "test"):
        entry = db_entry(which)
        if entry.get("kind") not in ("none", "mcp", None) and entry.get("how"):
            tools.append(os.path.basename(entry["how"].split()[0]))
    for tool in dict.fromkeys(tools):
        path = shutil.which(tool)
        report("PASS" if path else "FAIL", f"tool {tool}", path or "not found", f"install {tool}")

    code, out = run(["gh", "auth", "status", "-h", "github.com"])
    report("PASS" if code == 0 else "FAIL", "GitHub auth", first_line(out) if code else "logged in",
           "run `! gh auth login` in the session")

    code, out = run(["git", "config", "--global", "--get", "commit.gpgsign"])
    signing = out.strip() == "true"
    level = "WARN" if pf.get("require_commit_signing") else "PASS"
    report("PASS" if signing else level, "commit signing", "on" if signing else "off",
           "git config --global commit.gpgsign true (if your org expects signed commits)")

    for name in SKILL_FILES:
        path = os.path.join(HERE, name)
        report("PASS" if os.path.isfile(path) else "FAIL", f"workflow file {name}", "", f"restore {path}")
    kdir = path_of("knowledge_dir")
    for name in KNOWLEDGE_FILES:
        path = os.path.join(kdir, name)
        template = os.path.join(HERE, name.replace(".md", ".template.md"))
        report("PASS" if os.path.isfile(path) else "FAIL", f"knowledge file {name}", path,
               f"cp {template} {path} and fill it in")
    skills_dir, commands_dir = path_of("skills_dir"), path_of("commands_dir")
    for name in pf["skills"]:
        path = os.path.join(skills_dir, name)
        ok = os.path.isfile(os.path.join(path, "SKILL.md"))
        report("PASS" if ok else "FAIL", f"skill {name}", "" if ok else "missing or broken link",
               "install the skill (for example: pull your agent-skills clone, or relink the skill)")
    for name in pf["commands"]:
        candidates = [os.path.join(commands_dir, f"{name}.md"), os.path.join(skills_dir, name, "SKILL.md")]
        ok = any(os.path.isfile(c) for c in candidates)
        report("PASS" if ok else "FAIL", f"command /{name}", "", f"install {candidates[0]}")

    path = os.path.join(state_home, "work", key, "state.json")
    if os.path.isfile(path):
        with open(path) as f:
            t = json.load(f)
        members = t.get("tickets", [key])
        report("PASS", "state file", f"{key}: status {t.get('status')}, tickets {', '.join(members)}")
        for k in members if key.startswith("DEV-") else []:
            ok = os.path.isfile(os.path.join(state_home, "work", k, "state.json"))
            report("PASS" if ok else "FAIL", f"member ticket {k}", "", "run `sprint.py add` for it")
        repos = repos or t.get("repos") or []
    else:
        report("FAIL", "state file", path, "create it with sprint.py add / dev-new")
    intake_cfg = os.path.join(state_home, ".intake", "config.json")
    report("PASS" if os.path.isfile(intake_cfg) else "WARN", "ops-intake config", intake_cfg,
           f"run ops-intake `init` in {state_home} (only needed for the search-and-pick flow)")
    workspace = os.path.join(state_home, "work", key)
    report("PASS" if os.path.isdir(workspace) else "FAIL", "ticket workspace", workspace,
           f"mkdir -p {workspace} (sprint.py launch makes it)")

    if not repos:
        report("WARN", "repos", "none known yet", "Step 1.2 finds them; run preflight again with --repos")
    for repo in repos:
        path = os.path.join(repos_root, repo)
        if not os.path.isdir(os.path.join(path, ".git")):
            report("FAIL", f"repo {repo}", f"{path} is not a git clone",
                   f"git clone git@github.com:{org or '<org>'}/{repo}.git {path}")
            continue
        code, out = run(["git", "-C", path, "ls-remote", "--heads", "origin", integration, "main"])
        heads = [l.split("refs/heads/")[-1] for l in out.splitlines() if "refs/heads/" in l]
        if code:
            report("FAIL", f"repo {repo} origin", first_line(out), "check network, VPN and GitHub access")
        else:
            missing = {integration, "main"} - set(heads)
            report("WARN" if missing else "PASS", f"repo {repo} origin",
                   f"{integration} and main found" if not missing else f"no {', '.join(sorted(missing))} (K1)",
                   "check the branch model for this repo with the user")
        if org:
            code, out = run(["gh", "api", f"repos/{org}/{repo}", "--jq", ".permissions.push"])
            report("PASS" if code == 0 and out == "true" else "FAIL", f"repo {repo} push access",
                   out or "unknown", "ask for write access to the repo (PRs need it)")
        else:
            report("WARN", f"repo {repo} push access", "github_org not set", "set github_org in the config")

    check_db("prod", "PROD read-only DB (SELECT 1)", "FAIL", "check db.prod in the config and the network")


def db_entry(which):
    """db.<which> from the config. Older configs with a MySQL defaults file still work."""
    db = CFG.get("db") or {}
    entry = db.get(which)
    old = {"prod": "prod_replica_defaults_file", "test": "test_env_defaults_file"}[which]
    if (not entry or entry.get("kind") == "none") and db.get(old):
        return {"kind": "mysql", "how": f"mysql --defaults-file={db[old]} --connect-timeout=8 -N -e {{sql}}"}
    return entry or {"kind": "none"}


def check_db(which, name, level, fix):
    entry = db_entry(which)
    kind = (entry.get("kind") or "none").lower()
    if kind == "none":
        report("PASS", name, f"db.{which} kind none: data steps are skipped")
        return
    if kind == "mcp":
        report("PASS", name, f"MCP ({entry.get('how')}): the session checks it with the MCP tool")
        return
    how = os.path.expanduser(entry.get("how") or "")
    if "{sql}" not in how:
        report(level, name, f"db.{which}.how has no {{sql}}", f"fix db.{which}.how (K7)")
        return
    code, out = run(["sh", "-c", how.replace("{sql}", "'SELECT 1'")], timeout=20)
    report("PASS" if code == 0 else level, name, "connected" if code == 0 else first_line(out), fix)


def check_local():
    image = CFG["db"].get("local_image") or "none"
    schema = CFG["db"].get("schema") or "none"
    if image == "none":
        report("PASS", "local stack", "db.local_image none: Step 5b is skipped")
        return
    code, out = run(["docker", "info", "--format", "{{.ServerVersion}}"])
    report("PASS" if code == 0 else "FAIL", "Docker daemon", out if code == 0 else first_line(out),
           "start Docker")
    report("PASS", "local DB image", f"{image} · schema from {schema}")
    if schema == "live":
        check_db("prod", "schema source: PROD read-only DB", "FAIL", "check db.prod (K7)")
    if schema != "dbmap":
        min_gb = CFG["preflight"].get("min_free_gb", 10)
        free_gb = shutil.disk_usage(HOME).free / 1e9
        report("PASS" if free_gb >= min_gb else "WARN", "disk free", f"{free_gb:.0f} GB",
               f"free space: Docker stacks need about {min_gb} GB")
        return
    dbmap = os.path.expanduser(CFG["dbmap"]["repo"])
    ref = CFG["dbmap"].get("ref") or "origin/main"
    if not os.path.isdir(os.path.join(dbmap, ".git")):
        report("FAIL", "dbmap clone", dbmap, f"clone your schema atlas repository to {dbmap} (K20)")
    else:
        code, out = run(["git", "-C", dbmap, "fetch", "-q", "origin"], timeout=60)
        if code == 0:
            _, sha = run(["git", "-C", dbmap, "log", "-1", "--format=%h %cs", ref])
            report("PASS", "dbmap fetch", f"{ref} {sha}")
        else:
            report("FAIL", "dbmap fetch", first_line(out), "check GitHub access to the dbmap repository")
    min_gb = CFG["preflight"].get("min_free_gb", 10)
    free_gb = shutil.disk_usage(HOME).free / 1e9
    report("PASS" if free_gb >= min_gb else "WARN", "disk free", f"{free_gb:.0f} GB",
           f"free space: Docker stacks need about {min_gb} GB")


def check_uat():
    check_db("test", "test-environment DB (SELECT 1)", "FAIL",
             "connect the VPN if your test DB needs it (K11), then run preflight again")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--key", required=True)
    p.add_argument("--repos", default="", help="comma list; default: the ticket file's repos")
    p.add_argument("--stage", choices=["start", "local", "uat", "all"], default="start")
    p.add_argument("--quiet", action="store_true", help="print only WARN and FAIL lines")
    a = p.parse_args()
    repos = [r for r in a.repos.split(",") if r]

    if load_config():
        if a.stage in ("start", "all"):
            check_start(a.key, repos)
        if a.stage in ("local", "all"):
            check_local()
        if a.stage in ("uat", "all"):
            check_uat()

    verdict = "FAIL" if "FAIL" in results else "WARN" if "WARN" in results else "PASS"
    print(f"PREFLIGHT: {verdict} ({results.count('PASS')} pass, {results.count('WARN')} warn, "
          f"{results.count('FAIL')} fail)")
    sys.exit(1 if verdict == "FAIL" else 0)


if __name__ == "__main__":
    main()
