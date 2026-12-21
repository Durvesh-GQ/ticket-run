#!/usr/bin/env python3
"""Bring a ticket worktree up to date with its base branch before a graph update.

Usage: sync_worktree.py <worktree> [--base origin/develop]

- Fetches the base branch.
- Not behind: does nothing.
- Branch already pushed (has an upstream): never rebases (no force-push); only reports.
- Uncommitted changes: does not rebase; reports.
- Otherwise rebases onto the base. On a conflict it aborts the rebase and exits 2.

Exit codes: 0 up to date or rebased, 2 conflict (rebase aborted), 3 behind but skipped.
"""
import argparse
import subprocess
import sys


def git(wt, *args, check=True):
    r = subprocess.run(["git", "-C", wt, *args], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument("worktree")
    p.add_argument("--base", default="origin/develop")
    a = p.parse_args()
    wt = a.worktree
    remote, _, branch = a.base.partition("/")

    git(wt, "fetch", "-q", remote, branch)
    behind = int(git(wt, "rev-list", "--count", f"HEAD..{a.base}").stdout)
    if behind == 0:
        print(f"up to date with {a.base}")
        return 0
    own = int(git(wt, "rev-list", "--count", f"{a.base}..HEAD").stdout)

    if git(wt, "rev-parse", "--abbrev-ref", "@{u}", check=False).returncode == 0:
        print(f"SKIP: {a.base} moved {behind} commits; branch is pushed, so no rebase (no force-push)")
        return 3
    if git(wt, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        print(f"SKIP: {a.base} moved {behind} commits; uncommitted changes, so no rebase")
        return 3

    r = git(wt, "rebase", "-q", a.base, check=False)
    if r.returncode:
        git(wt, "rebase", "--abort", check=False)
        print(f"CONFLICT: rebase onto {a.base} aborted; worktree unchanged\n{r.stdout}{r.stderr}".rstrip())
        return 2
    if own:
        print(f"REBASED {own} own commits onto {behind} new {a.base} commits: run the tests again")
    else:
        print(f"FAST-FORWARD {behind} commits from {a.base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
