#!/usr/bin/env python3
"""Build MySQL CREATE TABLE statements from a "dbmap" schema atlas repository. Stdlib only.

A dbmap repository holds your production schema as information_schema dumps: raw/tables.txt,
raw/columns.txt and raw/indexes.txt. Each file is JSON shaped {"data": {"cols": [{"name": ...}],
"rows": [[...], ...]}} with the columns of information_schema.TABLES, COLUMNS and STATISTICS.
This tool fetches origin and reads those dumps from a git ref (default origin/main), so the local
working tree, which can hold unpushed edits, is never touched.

  dbmap_ddl.py TABLE [TABLE ...]          CREATE TABLE for each table, in the order given
  dbmap_ddl.py --list PATTERN             table names that contain PATTERN
  options: --repo PATH  --ref REF  --no-fetch

Defaults for --repo and --ref come from `dbmap.repo` and `dbmap.ref` in
~/.config/ticket-run/config.json (or the file in $TICKET_RUN_CONFIG).

Foreign keys are left out on purpose (see your ENVIRONMENT.md K24), so tables load in any order.
Generated-column expressions are not in the dumps: such a column is created as a plain column
and marked with a comment.
"""
import argparse
import json
import os
import subprocess
import sys

CONFIG_PATH = os.path.expanduser(os.environ.get("TICKET_RUN_CONFIG", "~/.config/ticket-run/config.json"))


def config_dbmap():
    """The `dbmap` section of the ticket-run config, or {} when the config is missing."""
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f).get("dbmap") or {}
    except (OSError, ValueError):
        return {}
EXPR_DEFAULTS = ("CURRENT_TIMESTAMP", "NOW()", "CURRENT_DATE", "CURRENT_TIME")


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout


def rows(repo, ref, name):
    """Rows of one raw dump as dicts keyed by the dump's column names."""
    data = json.loads(git(repo, "show", f"{ref}:raw/{name}.txt"))["data"]
    cols = [c["name"] for c in data["cols"]]
    return [dict(zip(cols, r)) for r in data["rows"]]


def quote(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "''") + "'"


def default_clause(col):
    default, extra = col["COLUMN_DEFAULT"], col["EXTRA"] or ""
    if default is None:
        return " DEFAULT NULL" if col["IS_NULLABLE"] == "YES" and col["COLUMN_KEY"] != "PRI" else ""
    if str(default).upper().startswith(EXPR_DEFAULTS):
        return f" DEFAULT {default}"
    if "DEFAULT_GENERATED" in extra:
        return f" DEFAULT ({default})"
    return f" DEFAULT {quote(default)}"


def column_sql(col):
    extra = (col["EXTRA"] or "").replace("DEFAULT_GENERATED", "").strip()
    sql = f"  `{col['COLUMN_NAME']}` {col['COLUMN_TYPE']}"
    sql += " NOT NULL" if col["IS_NULLABLE"] == "NO" else " NULL"
    if "GENERATED" in extra:
        return sql + f" /* dbmap: {extra}, expression unknown */"
    sql += default_clause(col)
    if extra:
        sql += f" {extra}"
    if col["COLUMN_COMMENT"]:
        sql += f" COMMENT {quote(col['COLUMN_COMMENT'])}"
    return sql


def index_sql(name, parts):
    cols = ", ".join(f"`{p['COLUMN_NAME']}`" for p in sorted(parts, key=lambda p: p["SEQ_IN_INDEX"]))
    if name == "PRIMARY":
        return f"  PRIMARY KEY ({cols})"
    kind = "FULLTEXT KEY" if parts[0]["INDEX_TYPE"] == "FULLTEXT" else (
        "UNIQUE KEY" if parts[0]["NON_UNIQUE"] in (0, "0") else "KEY")
    return f"  {kind} `{name}` ({cols})"


def table_sql(name, table, columns, indexes):
    lines = [column_sql(c) for c in sorted(columns, key=lambda c: c["ORDINAL_POSITION"])]
    by_name = {}
    for i in indexes:
        by_name.setdefault(i["INDEX_NAME"], []).append(i)
    lines += [index_sql(n, p) for n, p in sorted(by_name.items(), key=lambda kv: kv[0] != "PRIMARY")]
    collation = table["TABLE_COLLATION"] or "utf8mb4_0900_ai_ci"
    charset = collation.split("_")[0]
    return (f"DROP TABLE IF EXISTS `{name}`;\nCREATE TABLE `{name}` (\n" + ",\n".join(lines)
            + f"\n) ENGINE={table['ENGINE'] or 'InnoDB'} DEFAULT CHARSET={charset} COLLATE={collation};\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tables", nargs="*")
    p.add_argument("--list", metavar="PATTERN")
    p.add_argument("--repo", default=None, help="default: dbmap.repo in the config")
    p.add_argument("--ref", default=None, help="default: dbmap.ref in the config, else origin/main")
    p.add_argument("--no-fetch", action="store_true")
    a = p.parse_args()
    cfg = config_dbmap()
    a.repo = os.path.expanduser(a.repo or cfg.get("repo") or "")
    a.ref = a.ref or cfg.get("ref") or "origin/main"
    if not a.repo:
        sys.exit(f"No dbmap repository. Pass --repo, or copy config.example.json to {CONFIG_PATH} "
                 "and set dbmap.repo.")
    if not os.path.isdir(os.path.join(a.repo, ".git")):
        sys.exit(f"{a.repo} is not a git clone. Clone your schema atlas repository there, or fix dbmap.repo.")

    if not a.no_fetch:
        git(a.repo, "fetch", "-q", "origin")
    sha = git(a.repo, "rev-parse", "--short", a.ref).strip()
    tables = {t["TABLE_NAME"]: t for t in rows(a.repo, a.ref, "tables")}

    if a.list is not None:
        print("\n".join(sorted(n for n in tables if a.list in n)))
        return
    if not a.tables:
        p.error("name at least one table, or use --list")
    missing = [t for t in a.tables if t not in tables]
    if missing:
        sys.exit(f"not in dbmap {a.ref} ({sha}): {', '.join(missing)}")

    columns, indexes = rows(a.repo, a.ref, "columns"), rows(a.repo, a.ref, "indexes")
    print(f"-- Generated from dbmap {a.ref} ({sha}) by dbmap_ddl.py. Production schema, no data, no FKs.")
    print("SET FOREIGN_KEY_CHECKS = 0;\n")
    for name in a.tables:
        print(table_sql(name, tables[name],
                        [c for c in columns if c["TABLE_NAME"] == name],
                        [i for i in indexes if i["TABLE_NAME"] == name]))
    print("SET FOREIGN_KEY_CHECKS = 1;")


if __name__ == "__main__":
    main()
