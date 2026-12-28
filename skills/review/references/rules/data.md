# Data and concurrency

### DATA-01 Related writes without a transaction
- **Severity:** high
- **Find:** Two or more writes that must agree, made with separate commits or autocommit.
- **Breaks:** The process dies or the second write fails. An order exists with no items, or money left one account and never arrived.
- **Skip when:** A caller opens the transaction, or a job repairs the partial state.
- **Fix:** Put them in one transaction. If they are in different stores, see DATA-04.
- **Prove:** Raise an error between the writes and assert that neither is visible.

### DATA-02 Read, change, write without protection
- **Severity:** high
- **Find:** Code that loads a value, computes from it and saves it: balances, stock, counters, status changes, JSON fields, or an ORM `save()` of a whole object.
- **Breaks:** Two requests read the same value and one update is lost. Stock goes negative. A plain transaction does not prevent this at the default isolation level of Postgres.
- **Skip when:** The row is locked (`SELECT … FOR UPDATE`), a version is checked, isolation is serializable with a retry, or only one writer can exist.
- **Fix:** One conditional statement, such as `UPDATE … SET stock = stock - 1 WHERE id = ? AND stock >= 1`, and check the affected row count. Otherwise use a version column or a row lock.
- **Prove:** Run two real connections with a barrier between read and write. Assert that both changes count or that one is rejected.

### DATA-03 Network call inside a transaction or lock
- **Severity:** high
- **Find:** HTTP calls, message sends or other slow work between begin and commit, or while holding a lock.
- **Breaks:** The remote side slows down, so connections and row locks are held for seconds and the pool runs out. If the transaction then rolls back, the remote effect remains.
- **Skip when:** It is a rare administrative job on rows that nobody else uses.
- **Fix:** Commit an intent, make the call outside, then commit the result. Something must resume intents that were left behind.
- **Prove:** Delay the remote call and assert that another request on the same row does not wait.

### DATA-04 Two systems updated with no way to repair them
- **Severity:** critical
- **Find:** A database commit followed by publishing an event, calling an API, or writing to a search index or second database. Also the reverse order.
- **Breaks:** The process dies between the two. The order is saved but never shipped, or an event announces an order that was rolled back.
- **Skip when:** A reconciliation job or change data capture covers the gap, or losing the second write is accepted.
- **Fix:** Write the message to an outbox table in the same transaction, and have a relay publish it at least once. Consumers must handle duplicates.
- **Prove:** Fail right after the commit, restart, and assert that the message is still sent.

### DATA-05 Rule enforced only in application code
- **Severity:** medium
- **Find:** "Check that the email is free, then insert", or limits such as "one active subscription" with no matching constraint.
- **Breaks:** Two requests pass the check together. The duplicate then breaks code that expects one row.
- **Skip when:** A constraint exists and its violation is handled.
- **Fix:** Add a unique, partial unique, check or foreign key constraint, and turn its violation into a clear error.
- **Prove:** Insert the same value from two connections at once. Assert one row and one clean rejection.

### DATA-06 Lock that can stick, or that two owners can hold
- **Severity:** high
- **Find:** Locks in Redis or a table with no expiry; an expiry shorter than the work; a release that does not check the owner; set and expire as two commands.
- **Breaks:** The holder dies and the work never runs again. Or the lock expires mid-work, a second owner starts, and the first one deletes the second one's lock.
- **Skip when:** The lock only saves duplicate effort and duplicates do no harm.
- **Fix:** Set the lock with an expiry in one command, store an owner token and compare it on release. If correctness depends on it, use a database lock or check a fencing token on write.
- **Prove:** Pause the holder past the expiry and assert that its late write is rejected.

### DATA-07 Deadlocks and serialization errors not handled
- **Severity:** medium
- **Find:** Transactions that lock several rows in an order that varies, or use serializable or repeatable read isolation, with no retry.
- **Breaks:** The database aborts one of them, which is normal behavior, and the user sees a 500.
- **Skip when:** A session helper already retries the whole transaction.
- **Fix:** Lock rows in a fixed order. Retry the whole transaction a few times on those error codes, with no outside effects inside it.
- **Prove:** Force two transactions to lock in opposite order and assert that both succeed in the end.

### DATA-08 Cache can stay wrong
- **Severity:** medium
- **Find:** Cache entries with no expiry, deletion before the commit, or a write to the cache after the database without handling its failure.
- **Breaks:** One failed or badly timed invalidation leaves old prices or permissions in place indefinitely.
- **Skip when:** A short expiry limits the damage and old values are acceptable for that long.
- **Fix:** Always set an expiry. Invalidate after the commit. Read from the database wherever a decision depends on the value.
- **Prove:** Fail the cache delete and assert that the value corrects itself within the expiry.
