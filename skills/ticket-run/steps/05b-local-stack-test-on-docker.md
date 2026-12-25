# Step 5b — Local stack test on Docker (status: testing; required before Step 6)

Skip this step when `size=small_bug`, unless the plan changes a table, a migration, an API contract
or a cross-repo flow. On a skip: `note KEY "Step 5b skipped: small bug"` and go to Step 6.

The change runs on a local Docker stack, with the production schema (K20, `db.schema`), before any PR
exists. If `db.local_image` is `none`, skip this step: `note KEY "Step 5b skipped: no local DB image"`
and run only the repo's own integration tests in Step 5. Work in `$SPRINT/work/KEY/local/` (compose file, schema, seed, evidence). Use the Docker
project name `ticket-<key in lower case>` and free host ports, because other ticket sessions run
stacks at the same time.

0. **Check first:** `python3 $TR/preflight.py --key KEY --stage local` (Docker running, local DB image,
   schema source, disk space). On FAIL, tell the user the fix and wait.
1. **Pick the tables:** every table that the changed code and the flow around it read or write (from
   the code, Step 2 `impact`, and an org schema tool if you have one).
2. **Build `local/schema.sql`** from the schema source (`db.schema`, K20), fresh every time:
   - `dbmap`: `python3 $TR/dbmap_ddl.py <tables...> > local/schema.sql` (it fetches the repository and
     reads `origin/main`; note the SHA it prints).
   - `live`: read each table's definition through `db.prod` (`db_query.py prod "SHOW CREATE TABLE t"`,
     a read-only `pg_dump --schema-only -t t`, or the MCP tool's table metadata). Schema only, no rows.
   - `migrations`: start the empty database and run the repo's migrations instead of loading a file.
   Apply this ticket's own migrations (new tables, new columns) on top, in the repo's migration order.
3. **Start the stack** with `docker compose -p ticket-<key> up -d`:
   - The database from `db.local_image`, with the server version and schema name that production uses, started with the server
     settings from K10 (for example `--sql-mode` and `--default-time-zone`). Load `schema.sql`, then the
     migrations.
   - Redis, Kafka or other infra only when the changed code needs them.
   - Each changed service, built from its develop worktree, with env vars that point at the local
     database and cache. Services the change calls but does not change: run them from their own repo if
     they start locally, else mock them with `mockstar-mock`. External APIs (partner, payment gateway):
     always `mockstar-mock`.
   - Wait until every container is healthy, and prove each service answers a real request before you
     trust it.
4. **Seed the data** each test case needs, in `local/seed.sql`. Prefer synthetic rows. Rows copied from
   production (K7: `db.prod`, SELECT only) must have names, phones, emails, tax ids and account
   numbers masked as they are read.
5. **Run the cases**: call each changed API, or run each changed job, for every plan requirement and
   every `edge_case` in `prior`. For each one, record the request, the status, the response body, and
   the row counts before and after in each table it touches. A GET must change no row.
6. **Fix and repeat.** A failure goes back to Step 4 as a finding (one writer round, then the verifier),
   then run Step 5b again.
7. **Evidence and teardown.** Add to `test_evidence`: the schema source (and the dbmap SHA when it is
   `dbmap`), the tables loaded, the services
   that ran (real or mocked), and "N of N cases pass". Then run `docker compose -p ticket-<key> down -v`
   and say that the stack is down.
8. If a part cannot run locally (a service that will not start, a missing secret), say exactly which
   part and why in the evidence, and continue only with what did run. Do not open PRs until the user
   accepts that gap when a changed API never ran at all.

For `cutover`, the cutover-proof local pair is this stack: check that its tables match the schema
source for the same tables, and note any difference in the evidence.
