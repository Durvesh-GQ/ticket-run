# Environment knowledge base — give this file to every agent

<!--
TEMPLATE. Copy this file to <knowledge_dir>/ENVIRONMENT.md (default ~/.claude/ticket-run/ENVIRONMENT.md)
and replace every TODO with a fact about YOUR environment. The entries marked "(example)" use made-up
names (acme-*, example-*) to show the shape: replace or delete them.
Keep the ids K1–K26: the ticket-run step files cite them. Add your own facts from K27 on.
-->

Facts about branches, access, logs, deploys, services and Jira. `/ticket-run` and `/ticket-review`
read it once at their start and after a resume or a compaction (`/dev-start` does not). Every
planner, writer, verifier and tester agent gets its full text, together with `STANDARDS.md` and
`DECISIONS.md`.

Each fact has an id (K1, K2, ...). Cite the id when a fact drives a decision. A fact here can go out
of date: if you see evidence against one, say so, and do not act on the old fact. If a repo's own
`CLAUDE.md` disagrees about branches or deploys, this file wins unless the user says otherwise.

To add a fact: append it to the right section with the next free id and the date you learned it,
then tell the user what you added. Do not delete a fact; mark it `(OUTDATED <date>: <why>)`.

## Branches and deploys

- **K1** Branch to environment map. (example) `main` = production, `develop` = test environment (UAT),
  `staging` = staging.
- **K2** PR targets per repo. They live in `pr_targets` in the config; `sprint.py targets REPO` prints
  them. TODO: say here why a repo has extra targets.
- **K3** Dead or legacy branch names that old tickets still mention, and what they map to now. TODO.
- **K4** Branch names: `feature/<KEYS>-<slug>-<target>`. TODO: add any org rule on names.
- **K5** Long-lived branches that diverged: patch each branch in its own worktree. Never copy a whole
  file across branches. TODO: list them.
- **K6** Local checkouts in `<repos_root>/<repo>` can be stale. Read `origin/<branch>`, never the local
  branch.

## Access and data

- **K7** DB access: `db.prod` and `db.test` in the config (MySQL, Postgres, any SQL client, an MCP tool
  such as Metabase, or none). Read with `ticket-run/db_query.py prod|test "<SELECT>"`. Production =
  read-only access only, SELECT only, with `LIMIT` and a query time limit. TODO: add other environments.
- **K8** Production secrets and production API calls. TODO: for example "never read `.env.prod`; for a
  production API call, ask the user for a short-lived token; never save it to a file".
- **K9** Test-environment (UAT) database: TODO host, schema name, writer or reader, how to reach it.
- **K10** DB server settings a local copy must match before you trust a local result. (example) sql_mode
  `NO_ENGINE_SUBSTITUTION`, time zone `+00:00`.
- **K11** Network: TODO which systems need a VPN, and any VPN egress IP to leave out of customer counts.

## Logs and monitoring

- **K12** Production logs: TODO which MCP or tool, which environments have no log access.
- **K13** Log query tips: TODO labels to filter on, retention, safe query windows.

## CI/CD

- **K14** Deploy flow to the test environment. (example) `<service>-ci` builds the image →
  `acme-cd` updates the deploy config → the user syncs the deploy tool by hand. TODO.
- **K15** CI and CD job names per service. Fill in a CD job name when you learn it.
  | Service | CI job | CD job |
  |---|---|---|
  | example-api (example) | `example-api-ci` (params GIT_BRANCH=develop; tag `develop-<sha7>`) | `acme-cd` (params SERVICE=example-api, IMAGE_TAG) |
- **K16** Where test-environment config lives (deploy values, env vars, ingress). TODO.
- **K17** How to prove the new code runs after a deploy (a response or log line only the new code
  gives). TODO: known traps, for example a build cache that ships a stale binary.

## Services and routing

- **K18** Service pairs: an old service and the service that replaces it. A change can land in both.
  TODO, or "none".
- **K19** Hosts per service and environment for tests. TODO.
- **K20** Production schema source (`db.schema` in the config):
  - `dbmap`: a repository of MySQL information_schema dumps (`dbmap.repo`); `ticket-run/dbmap_ddl.py`
    prints CREATE TABLE SQL from it.
  - `live`: read the schema from `db.prod` (MySQL `SHOW CREATE TABLE`, Postgres `pg_dump --schema-only`
    through a read-only role, or the MCP tool's table metadata).
  - `migrations`: build it by running the repo's migrations on an empty database.
  - `none`: no schema step; Step 5b uses only the repo's own test setup.
  TODO: which one, who keeps it fresh.

## Jira and process

- **K21** Jira: TODO cloudId, project key (for example PROJ), board id, sprint field id. Which sprints
  the MCP can and cannot change.
- **K22** Ask the user before you post ANY Jira comment. One approval covers one comment. Status
  transitions do not need approval.
- **K23** Work intake: `/ops-intake` runs in the state folder (`--root <state_home>`, config
  `.intake/config.json`, one source `jira`). Jira search results go in through `bin/jira_signals.py`.
- **K24** New tables: TODO your rule (for example "indexed id columns, no foreign key constraints").
- **K25** Only the user deploys to the test environment, staging and production.
- **K26** Parity first: a port copies the old behaviour, bugs included. Improvements become separate
  tickets.

## Your own facts

- **K27** (example, 2026-01-01, user, PROJ-123) The `example-worker` repo runs its tests only with
  `make test-local`; plain `pytest` misses the fixtures.
