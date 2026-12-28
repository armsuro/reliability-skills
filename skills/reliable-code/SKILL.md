---
name: reliable-code
description: Guides writing backend code that survives production failures. Use while writing or changing server code that calls a network service, writes to a database, uses a queue, cache, lock or background job, handles webhooks or payments, adds a migration, or defines cloud infrastructure. Not for frontend code, or for reviewing code that is already written.
---

# Reliable code

Build the failure handling in as you write. Keep it in proportion: an internal read-only
endpoint needs far less than a payment flow. Follow the patterns the project already has.

## Before you write

If the project has `.reliability/context.md` or `.reliability/rules/`, read them.

List the side effects of the flow in order. For each one, decide what happens if it is slow,
if it fails, if it succeeded but looked failed, if the process dies right after it, and if it
runs twice. If an answer is "data is lost" or "the user pays twice", change the design now.
The usual changes are the order of the steps, a unique constraint, or an outbox.

## While you write

- **Every network call has a timeout**, shorter than the caller's own deadline.
- **Retry only what is safe to repeat**: transient errors, a few attempts, exponential backoff
  with jitter, at one layer only.
- **Anything that can be repeated has one effect.** Enforce it with an idempotency key and a
  unique constraint, not with a check before the write.
- **A timeout means "unknown", not "failed".** Look up the result or repeat with the same key.
- **Writes that belong together share one transaction**, with no network calls inside it.
- **Update shared values atomically**: in one statement, with a version check, or with a lock.
- **Database and message broker together need an outbox.** Two separate writes will diverge.
- **Acknowledge a message after its work is durable**, and send repeated failures to a
  dead-letter queue.
- **Put a limit on everything**: page size, batch size, concurrency, queue length, cache size,
  request body.
- **Never turn a failure into a success.** Let the error through, or return a fallback that the
  caller can tell apart from real data. Log it with the IDs needed to find the record.
- **A call to another service is a contract.** Pass the deadline, the business ID and the correlation
  ID along, and assume that either side may be deployed or rolled back alone.
- **On SIGTERM**, stop taking work, finish what is running, then exit.
- **Schema and message changes work with the old and the new code at once**, because both run
  during a deploy.
- **Write migrations for a table that is large and busy.** Even adding a column needs a lock
  timeout. Build indexes online, backfill in batches in a separate job, and read
  `../reliability-review/references/rules/migrations.md` first.
- **Check outside data when it enters**: requests, responses, messages, stored JSON, environment
  variables. Types alone check nothing at run time.
- **Await or handle every async call**, and do not hide type errors or create import cycles.
- **Avoid single points of failure**: state in one process, one worker that owns a job, one zone.
  For cloud resources, read the platform's file in `../reliability-review/references/cloud/`.

Read the file for the language you are writing in
`../reliability-review/references/languages/`, relative to the directory that holds this file:
`javascript`, `python`, `go`, `java` (and Kotlin), `csharp`, `php`, `ruby` or `rust`. It lists the
defaults and traps of the common libraries. For detail on a rule, read the matching file in
`../reliability-review/references/rules/`.

## Before you finish

Go through the side effects again against the code you wrote. Add at least one test for the
failure that would hurt most. Tell the user about any failure you chose not to handle, and why.
