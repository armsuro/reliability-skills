# Deploys and contracts

During a rolling deploy, old and new code run together on one database and one queue. After a
rollback, the old code runs on whatever the new code left behind.

### CHG-01 Migration breaks the code that is still running
- **Severity:** critical
- **Find:** Dropping or renaming a column or table, changing its type, or adding `NOT NULL` without a default, in the same release as the code that needs it.
- **Breaks:** Old replicas fail on every query until the deploy ends, and a rollback fails too.
- **Skip when:** The service stops for deploys, or no released code uses the column.
- **Fix:** Expand, then contract: add the new form, write both, backfill, switch the reads, and remove the old form in a later release.
- **Prove:** Run the previous release's tests against the new schema.

### CHG-02 Message or API change that the other side cannot read
- **Severity:** high
- **Find:** Fields removed, renamed or made required in events, queued jobs, cached objects or APIs. Job classes or arguments renamed. New enum values sent to strict readers.
- **Breaks:** Messages written before the deploy are read after it, and the reverse. They fail or are dropped.
- **Skip when:** Producer and consumer always change together and nothing is stored in between.
- **Fix:** Add optional fields only. Teach readers the new form first, then change the writers. Use a new version or cache key for a breaking change.
- **Prove:** Give the new consumer an old message, and the old consumer a new one.
