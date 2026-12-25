#!/usr/bin/env python3
"""Run one read-only query on a configured database. Stdlib only.

Usage:
  db_query.py prod "SELECT id, status FROM orders WHERE id = 42"
  db_query.py test "SELECT 1"
  db_query.py --show prod          print how this database is reached, run nothing

The `db` section of the ticket-run config says how each database is reached:
  "db": {
    "prod": {"kind": "mysql",    "how": "mysql --defaults-file=~/.config/ticket-run/ro.cnf -N -e {sql}"},
    "test": {"kind": "postgres", "how": "psql service=uat_ro -At -c {sql}"},
    ...
  }
- kind "mysql", "postgres", "sqlite" or any other SQL client: `how` is a shell command; {sql} is
  replaced by the quoted query.
- kind "mcp" (for example Metabase): `how` names the MCP tool and its arguments. This script cannot call
  an MCP tool; it prints what the session must call instead.
- kind "none": there is no such database; the step that needs it is skipped.

Only reads are allowed: SELECT, WITH, SHOW, DESCRIBE, DESC, EXPLAIN. Anything else is refused.
"""
import json
import os
import re
import shlex
import subprocess
import sys

CONFIG_PATH = os.path.expanduser(os.environ.get("TICKET_RUN_CONFIG", "~/.config/ticket-run/config.json"))
READ_ONLY = re.compile(r"^\s*(select|with|show|describe|desc|explain)\b", re.I)
WRITE_WORDS = re.compile(r"\b(insert|update|delete|replace|merge|drop|alter|create|truncate|grant|revoke|"
                         r"call|exec|execute|lock|set|copy|load|into\s+outfile)\b", re.I)


def db_config(name):
    try:
        with open(CONFIG_PATH) as f:
            db = json.load(f).get("db") or {}
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read {CONFIG_PATH}: {e}")
    entry = db.get(name)
    if entry is None:
        # Older configs: a MySQL defaults file per database.
        old = {"prod": "prod_replica_defaults_file", "test": "test_env_defaults_file"}.get(name)
        if old and db.get(old):
            return {"kind": "mysql", "how": f"mysql --defaults-file={db[old]} -N -e {{sql}}"}
        sys.exit(f"db.{name} is not in the config. Add it (kind + how), or set kind \"none\".")
    return entry


def check_read_only(sql):
    body = re.sub(r"'[^']*'|\"[^\"]*\"", "''", sql)  # ignore words inside string literals
    if not READ_ONLY.match(body) or WRITE_WORDS.search(body) or ";" in body.strip().rstrip(";"):
        sys.exit("refused: only one read-only statement (SELECT, WITH, SHOW, DESCRIBE, EXPLAIN) is allowed")


def main():
    args = sys.argv[1:]
    show = "--show" in args
    args = [a for a in args if a != "--show"]
    if not args or (not show and len(args) != 2):
        sys.exit(__doc__)
    name = args[0]
    entry = db_config(name)
    kind = (entry.get("kind") or "").lower()
    how = os.path.expanduser(entry.get("how") or "")
    if show:
        print(f"db.{name}: kind {kind or '?'} · {how or '(no how)'}")
        return
    if kind == "none":
        sys.exit(f"db.{name} is kind none: skip this step and say so in the evidence.")
    sql = args[1]
    check_read_only(sql)
    if kind == "mcp":
        print(f"MCP database: call `{how}` from the session with this query (read-only):\n{sql}")
        sys.exit(3)
    if "{sql}" not in how:
        sys.exit(f"db.{name}.how has no {{sql}} placeholder")
    cmd = how.replace("{sql}", shlex.quote(sql))
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
