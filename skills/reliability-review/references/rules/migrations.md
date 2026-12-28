# Migrations on large and busy tables

These problems do not show in development, because they depend on the size of the table and on the
traffic during the migration. The review usually cannot see either one. Treat a table as large and
busy if `.reliability/context.md` says so, or if it grows with users or traffic (users, orders,
payments, events, messages, logs). Otherwise report the problem as **unconfirmed** and ask for the
row count and the write rate.

Check what each statement does in the installed database version:

| Operation | Postgres | MySQL 8 (InnoDB) | Safer way |
|---|---|---|---|
| Add a nullable column | Short exclusive lock | Instant | `lock_timeout` and retry |
| Add a column with a constant default | Short lock since version 11, full rewrite before | Instant | Same |
| Add a column with a volatile default, such as `gen_random_uuid()` | Full rewrite, blocks reads and writes | Check with `ALGORITHM=` | Add it empty, set the default, backfill |
| Set `NOT NULL` | Full scan, blocks reads and writes | Rebuild, writes continue | Postgres 12+: add `CHECK (… IS NOT NULL) NOT VALID`, validate it, then set `NOT NULL` |
| Change a type | Usually a full rewrite. Not for `varchar` to `text` or to a longer `varchar` | Usually a copy, blocks writes | New column, write both, backfill, switch |
| Create an index | Blocks writes | Writes continue | Postgres: `CONCURRENTLY` |
| Add a foreign key | Scan, blocks writes on both tables | Copy, blocks writes | Postgres: `NOT VALID`, then `VALIDATE` |
| Add a unique constraint | Blocks reads and writes while it builds the index | Writes continue | Postgres: unique index `CONCURRENTLY`, then `ADD CONSTRAINT … USING INDEX` |

In MySQL, write `ALGORITHM=INSTANT` or `ALGORITHM=INPLACE, LOCK=NONE` in the statement, so that it
fails instead of falling back to a copy. For changes with no online form, use `gh-ost` or
`pt-online-schema-change`.

### MIG-01 Schema change waits for a lock and blocks everyone behind it
- **Severity:** high
- **Find:** Any `ALTER TABLE`, even an instant one such as adding a column, on a table with constant traffic, with no `lock_timeout` (Postgres) or a long `lock_wait_timeout` (MySQL, 1 year by default).
- **Breaks:** The change needs an exclusive lock for a moment. One long query or open transaction makes it wait, and every read and write that arrives later waits behind it. A one-millisecond change takes the table down for minutes.
- **Skip when:** The migration tool sets the timeout for every migration, or the table is new.
- **Fix:** Set a lock timeout of a few seconds and retry with pauses. Look for long transactions first, and run it away from peak traffic and from long reports.
- **Prove:** Open a transaction that reads the table, run the migration, then run a simple `SELECT`. Assert that the `SELECT` is not blocked for longer than the timeout.

### MIG-02 Change that rewrites or scans the whole table under a lock
- **Severity:** critical
- **Find:** The operations marked as a rewrite, scan or copy in the table above. Also a stored generated column, or an auto-incrementing column added to an existing table.
- **Breaks:** Instant on 1,000 rows. On 100 million rows, the table is locked for minutes or hours, and cancelling it means starting again. The rewrite also needs free disk space for a second copy.
- **Skip when:** The table is new, or known to be small.
- **Fix:** Use the safer way from the table, in separate steps.
- **Prove:** Run it on a copy with production size while writes go on. Measure how long they wait.

### MIG-03 Index build blocks writes or leaves a broken index
- **Severity:** high
- **Find:** In Postgres, `CREATE INDEX` or `DROP INDEX` without `CONCURRENTLY`. `CONCURRENTLY` inside a migration that the tool wraps in a transaction. `IF NOT EXISTS` with no check for an invalid index left by a failed run.
- **Breaks:** Writes stop for the whole build. Or a failed concurrent build leaves an invalid index that slows down writes, is never used, and is skipped on the next run because it "exists". A short `lock_timeout` can cause this: a concurrent build waits for older transactions, and the timeout applies to those waits too.
- **Skip when:** The table is created in the same migration.
- **Fix:** Build it concurrently in its own migration with the transaction turned off and without a short `lock_timeout`. Before a retry, drop the invalid index.
- **Prove:** Write to the table during the build. Cancel a build, run it again, and check that the index is valid.

### MIG-04 Backfill or delete in one large step
- **Severity:** high
- **Find:** An `UPDATE` or `DELETE` over a large table in one statement, or a data change inside a schema migration.
- **Breaks:** Rows stay locked until the end, replicas fall behind, the disk fills with logs, and a deploy that times out rolls all of it back.
- **Skip when:** The table is small.
- **Fix:** A separate job that works in small batches by key, commits each one, saves its position, pauses when replicas fall behind, and can run again safely. Rows written during the backfill must already get the new value.
- **Prove:** Stop it halfway while writes go on, restart it, and assert that no row is missed or overwritten with old data.

### MIG-05 Several changes held in one transaction
- **Severity:** high
- **Find:** One migration that alters several tables, or alters a table and then does slow work. In Postgres, most tools put a whole migration in one transaction.
- **Breaks:** The lock from the first quick change is held until the last slow one ends. Two tables locked in a different order from the application's can deadlock.
- **Skip when:** All the statements are instant and touch one table.
- **Fix:** One locking change per migration. Keep slow work out of it.
- **Prove:** List the locks held (`pg_locks`) while the last statement runs.

### MIG-06 Migration tied to application startup
- **Severity:** high
- **Find:** Migrations run in the app's start code, an entrypoint or an init container, with several replicas, a startup probe or a deploy time limit.
- **Breaks:** All replicas run it at once. Or the platform kills the slow migration as "not healthy", starts it again, and the deploy never finishes.
- **Skip when:** The tool takes a lock, and every migration is known to be quick.
- **Fix:** Run migrations once, as a separate step before the rollout, with their own time limit and an alert.
- **Prove:** Start two replicas together with a slow migration. Assert that it runs once and nothing is killed.

### MIG-07 Migration that cannot continue after a failure
- **Severity:** medium
- **Find:** Several statements in MySQL, where each schema change commits by itself. Steps outside a transaction. Migrations that fail when they are run again.
- **Breaks:** It stops at the third of five steps. It cannot run again, because the first two exist, and the deploy is stuck until someone repairs the database by hand.
- **Skip when:** The database rolls back the whole migration, as Postgres does inside a transaction.
- **Fix:** One change per migration, or steps that check whether they were already done.
- **Prove:** Make it fail after each step, then run it again.

### MIG-08 Key column that will run out of numbers
- **Severity:** high
- **Find:** `int` or `serial` keys, or `int` foreign keys that point to a `bigint`, on tables that grow with traffic. The limit is 2,147,483,647, and failed inserts and upserts use up numbers too.
- **Breaks:** One day every insert fails. The repair is a change of type on the largest table, during the outage.
- **Skip when:** The table is small by nature.
- **Fix:** Use `bigint` from the start. For an existing table, alert on how much is used, and move to a new column early.
- **Prove:** Set the sequence close to its limit in a test and insert.
