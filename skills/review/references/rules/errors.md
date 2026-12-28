# Error handling

Generated code often hides errors so that the happy path looks clean. Read every `catch` and
`except` with suspicion.

### ERR-01 Error swallowed
- **Severity:** high
- **Find:** Empty catch blocks, `except Exception: pass`, a log followed by carrying on as if it had worked, ignored `err` values in Go, ignored return codes.
- **Breaks:** A write fails and the next steps run on bad assumptions. It is found weeks later from the damaged data.
- **Skip when:** The operation is optional, its failure is logged or counted, and nothing later depends on it.
- **Fix:** Let it propagate. Catch only the errors you can handle, at the place where you can handle them.
- **Prove:** Make the operation fail and assert that the caller is told.

### ERR-02 Failure presented as real data
- **Severity:** high
- **Find:** A catch that returns `[]`, `0`, `null`, `true`, mock data or a 200, so that the caller cannot tell it from a real answer.
- **Breaks:** The balance shows 0. A sync sees "no items" and deletes everything. A permission or fraud check passes because the service was down.
- **Skip when:** The type or a flag marks the result as degraded and the callers use it.
- **Fix:** Raise the error, or return a result that says it is degraded. Decide on purpose whether each check fails open or closed.
- **Prove:** Fail the dependency and assert that the response differs from the empty case.

### ERR-03 Async error with no one to catch it
- **Severity:** high
- **Find:** Promises with no `await` or `catch`, async callbacks passed to `forEach` or event emitters, async Express 4 handlers with no wrapper, streams with no `error` listener, goroutines that can panic, asyncio tasks whose result is never read.
- **Breaks:** Node or Go stops the whole process because of one request. In asyncio, the task just disappears.
- **Skip when:** A wrapper or framework version handles it. Express 5 forwards rejected promises.
- **Fix:** Await it, or attach a handler. Keep references to background tasks and check their results.
- **Prove:** Reject inside it. Assert that the process survives and the error is recorded.

### ERR-04 Caller gets the wrong signal
- **Severity:** medium
- **Find:** A 200 with an error in the body, a 500 for bad input, a 400 or 404 for a dependency outage, or a webhook that answers 200 before the event is stored.
- **Breaks:** Callers, load balancers and webhook senders use the status to decide on retries. They retry what cannot work and drop what would have.
- **Skip when:** It is the documented contract of the API, as with GraphQL errors.
- **Fix:** 4xx when the caller must change something, 503 or 429 with `Retry-After` when a retry may work, and 2xx only once the result is durable.
- **Prove:** Fail the dependency and assert a retryable status.

### ERR-05 Flow stops halfway with no way forward
- **Severity:** high
- **Find:** Flows of several steps across systems (reserve, charge, ship) in which a later failure leaves the earlier steps in place, or in which the undo step can itself fail unnoticed.
- **Breaks:** The customer has paid and has no order. Records stay in `processing` for good.
- **Skip when:** The queue retries the entire flow and each step is safe to repeat.
- **Fix:** Store the state of each step. Have a job that finds stuck flows and finishes or reverses them.
- **Prove:** Fail after each step in turn, run the recovery, and assert a consistent final state.

### ERR-06 Error path does not clean up
- **Severity:** medium
- **Find:** Locks, temporary files, "in progress" flags, counters or reservations that are released only on success.
- **Breaks:** One exception leaves the flag set and the work is blocked until someone clears it by hand.
- **Skip when:** An expiry clears it in an acceptable time.
- **Fix:** Release in `finally`, `with` or `defer`. Add an expiry for the case where the process dies.
- **Prove:** Raise in the middle and assert that the next run can start.

### ERR-07 Process keeps running after an unknown error
- **Severity:** high
- **Find:** `process.on('uncaughtException')` or `unhandledRejection` handlers that log and carry on, a recover or catch around a main loop that hides every error, or a service with no last-resort handler that records why it died.
- **Breaks:** Locks, connections and half-changed state stay behind in a process that still looks healthy. It gives wrong answers until someone restarts it.
- **Skip when:** The error is contained in one request or job, and shared state cannot be affected.
- **Fix:** Fix the missing `await` or `catch` at its source (ERR-03). In the last-resort handler, record the error, shut down with a time limit, exit with a failure code, and let the platform start a new process.
- **Prove:** Throw outside a request and assert that the error is recorded and the process exits.
