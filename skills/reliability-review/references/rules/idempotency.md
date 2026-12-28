# Duplicates and idempotency

Networks, queues, webhooks, users and deploys all repeat things. Assume that every request and
message will arrive at least twice.

### IDEM-01 Repeating a request repeats its effect
- **Severity:** high
- **Find:** Endpoints that create, charge, send or increment, with no idempotency key and no natural unique key.
- **Breaks:** The client times out and tries again, or the user clicks twice. There are now two orders.
- **Skip when:** The operation sets a value rather than adding to it, or a unique constraint rejects the second one.
- **Fix:** Accept an idempotency key, store it with the result under a unique constraint in the same transaction as the effect, and return the stored result on a repeat.
- **Prove:** Send the same request twice, one after the other and at the same time. Assert one effect and equal responses.

### IDEM-02 Retrying a remote write without an idempotency key
- **Severity:** critical
- **Find:** A retry (manual, library or queue) around a payment, transfer, message or create call that passes no key, or makes a new key for each attempt.
- **Breaks:** The provider did the work but the response was lost. The retry does it again, and the customer is charged twice.
- **Skip when:** The provider removes duplicates by a business ID that you send, or the SDK adds one key across its own retries.
- **Fix:** Create the key once per business operation, store it before the first call, and send the same key on every attempt.
- **Prove:** Use a fake that records the charge and then times out. Assert one charge after the retries.

### IDEM-03 Webhook or message handler assumes one delivery
- **Severity:** high
- **Find:** Handlers for webhooks, queue messages or events that write or send without checking the event ID.
- **Breaks:** Almost all providers and brokers deliver at least once. A redelivery adds credit or sends mail again.
- **Skip when:** The effect is naturally repeatable, such as an upsert to a state that does not go backwards.
- **Fix:** Insert the event ID into a table with a unique constraint, in the same transaction as the effect. Skip on conflict.
- **Prove:** Deliver the same event twice and assert one effect.

### IDEM-04 Duplicate check is separate from the write
- **Severity:** high
- **Find:** `if not exists(key): do_work(); save(key)`, or a cache lookup used as the only guard.
- **Breaks:** Two copies arrive together and both pass the check. Or the process dies after the work and before the save, and the retry does it all again.
- **Skip when:** A unique constraint or a row lock backs up the check.
- **Fix:** Claim the key first with an atomic insert, or write it in the same transaction as the effect. Record "in progress" as well as "done", and handle a claim whose owner died.
- **Prove:** Run two copies at once with a barrier after the check. Then crash after the work and run again.

### IDEM-05 Timeout treated as failure
- **Severity:** critical
- **Find:** A timeout on a write that is handled by marking the record failed, refunding, releasing stock or telling the user to try again.
- **Breaks:** The write went through. The records now disagree, and the user pays for an order marked as failed.
- **Skip when:** The operation is a read, or can be repeated safely and is repeated.
- **Fix:** Record the state as unknown or pending. Settle it by looking the operation up, repeating with the same key, or a reconciliation job.
- **Prove:** Use a fake that succeeds and then times out. Assert that the final state matches the provider's.
