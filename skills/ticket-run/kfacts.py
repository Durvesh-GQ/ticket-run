#!/usr/bin/env python3
"""Print only the named facts from ENVIRONMENT.md in the knowledge folder.

Usage: kfacts.py K1 K5-K7 K24
A fact starts at a line "- **Kn**" and runs until the next fact or heading. The folder is
`knowledge_dir` from the config (~/.config/ticket-run/config.json or $TICKET_RUN_CONFIG),
default ~/.claude/ticket-run.
"""
import json
import os
import pathlib
import re
import sys

CONFIG = os.path.expanduser(os.environ.get("TICKET_RUN_CONFIG", "~/.config/ticket-run/config.json"))


def env_file():
    kdir = "~/.claude/ticket-run"
    if os.path.exists(CONFIG):
        kdir = json.load(open(CONFIG)).get("knowledge_dir", kdir)
    return pathlib.Path(os.path.expanduser(kdir)) / "ENVIRONMENT.md"


def wanted(args):
    ids = set()
    for a in args:
        m = re.fullmatch(r"K(\d+)(?:-K?(\d+))?", a.strip(","))
        if not m:
            sys.exit(f"bad id: {a}")
        lo = int(m.group(1))
        ids.update(range(lo, int(m.group(2) or lo) + 1))
    return ids


def main():
    ids = wanted(sys.argv[1:])
    keep = False
    for line in env_file().read_text().splitlines():
        start = re.match(r"- \*\*K(\d+)\*\*", line)
        if start:
            keep = int(start.group(1)) in ids
        elif line.startswith("#"):
            keep = False
        if keep:
            print(line)


if __name__ == "__main__":
    main()
