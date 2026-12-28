# Queues, jobs and schedules

### JOB-01 Message acknowledged before the work is done
- **Severity:** critical
- **Find:** An ack, delete or offset commit before processing; auto-ack or auto-commit with slow or parallel handling; Celery with its default early acknowledgement on work that matters.
- **Breaks:** The worker is killed by a deploy or runs out of memory in the middle. The message is gone and nobody knows.
- **Skip when:** Losing the message is accepted, such as for metrics.
- **Fix:** Acknowledge after the work is durable, and make the handler safe to repeat (IDEM-03).
- **Prove:** Kill the worker during processing and assert that the message is delivered again.

### JOB-02 A bad message is retried forever or dropped
- **Severity:** high
- **Find:** No maximum number of attempts, no dead-letter queue, immediate requeue on every error, or a catch that acknowledges and forgets.
- **Breaks:** One malformed message blocks its partition or loops at full speed. Or real work disappears silently.
- **Skip when:** The broker is configured with a limit and a dead-letter queue.
- **Fix:** Limit the attempts, add backoff, send what is left to a dead-letter queue, alert on it, and have a way to replay it.
- **Prove:** Send a message that always fails, then a good one. Assert that the good one completes and the bad one is kept.

### JOB-03 Work can outlast its lease
- **Severity:** high
- **Find:** Processing time that can pass the visibility timeout, ack deadline, `max.poll.interval.ms` or job lock, with no extension.
- **Breaks:** The broker assumes the worker died and gives the message to another one. Both run, and under load every message is processed again and again.
- **Skip when:** The client extends the lease automatically, or a hard time limit is shorter than the lease.
- **Fix:** Set a hard time limit on the work below the lease, or extend the lease while working. Split long jobs.
- **Prove:** Make the work slower than the lease and assert one effect.

### JOB-04 Important work only in process memory
- **Severity:** high
- **Find:** Un-awaited promises, `asyncio.create_task`, `BackgroundTasks`, goroutines, `setTimeout` or an in-memory list used for work the user was told would happen.
- **Breaks:** Each deploy or crash drops whatever was waiting. Errors go nowhere.
- **Skip when:** The work is best effort, or a durable record lets something pick it up again.
- **Fix:** Store the work before you answer: a job table or a queue. At the least, track it and finish it on shutdown.
- **Prove:** Respond, kill the process at once, restart, and assert that the work still happens.

### JOB-05 Scheduled job overlaps, repeats or is missed
- **Severity:** medium
- **Find:** A scheduler inside an app that has several replicas; jobs that can run longer than their interval; jobs that select "the last hour" by the current time.
- **Breaks:** Each replica sends the invoice. A slow run overlaps the next one. A run missed during a deploy leaves a gap forever.
- **Skip when:** The platform guarantees one run at a time and the job works from stored state.
- **Fix:** One owner per run (a lock, or a unique row for the job and its period), and process from a stored position instead of the clock.
- **Prove:** Start two at once and assert one effect. Skip a run and assert that the next one catches up.

### JOB-06 Assumes messages arrive in order
- **Severity:** medium
- **Find:** Handlers that apply events as they come (`created`, `updated`, `cancelled`) on a queue or webhook without ordering, or with parallel consumers.
- **Breaks:** A retry puts an old update after a newer one, and the cancelled order becomes active.
- **Skip when:** Messages are partitioned by entity and handled one at a time, including retries.
- **Fix:** Carry a version and ignore older ones, or treat the event as a signal and fetch the current state.
- **Prove:** Deliver the events in reverse and assert the correct final state.

### JOB-07 One bad item fails or hides in the batch
- **Severity:** medium
- **Find:** A loop where one exception ends the batch, or bulk APIs (SQS batch, Elasticsearch bulk, `Promise.all`) whose per-item results are not checked.
- **Breaks:** Items after the bad one are never handled, items before it are done again, or partial failures count as success.
- **Skip when:** The batch is meant to be all or nothing, in one transaction.
- **Fix:** Handle and record each item's result, and retry only the failed ones.
- **Prove:** Put a bad item in the middle. Assert that the others complete once and the bad one is reported.
