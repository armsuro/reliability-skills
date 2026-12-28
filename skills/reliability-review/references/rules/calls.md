# Calls to other services

### CALL-01 Outbound call without a timeout
- **Severity:** high
- **Find:** HTTP, gRPC, database, cache or SDK calls with no timeout on the call, the client or the context.
- **Breaks:** The dependency hangs instead of failing. Every worker ends up waiting on it, and the whole service stops, including the parts that do not need it.
- **Skip when:** A shared client, a context deadline or a library default gives a reasonable limit.
- **Fix:** Set connect and total timeouts on the shared client. Base the value on the dependency's normal slow response, not on a guess like 60s.
- **Prove:** Point the client at a local server that accepts and never answers. Assert that it gives up in time.

### CALL-02 Timeouts longer than the caller will wait
- **Severity:** medium
- **Find:** Timeout × attempts + backoff is longer than the caller's own timeout, the load balancer's limit or the message lease.
- **Breaks:** The caller gives up and retries while this side is still working, so load multiplies exactly when the system is slow.
- **Skip when:** The work continues in the background by design and the caller gets a status to check.
- **Fix:** Pass a deadline down, and stop retrying when too little of it is left.
- **Prove:** Make the dependency slow and assert that the total time stays under the caller's limit.

### CALL-03 Retry without backoff, jitter or a limit
- **Severity:** high
- **Find:** Retry loops with a fixed or zero delay, `while true` around a call, or a retry library set up without a maximum.
- **Breaks:** The dependency has a short problem. All clients retry in step and keep it down.
- **Skip when:** It is one immediate retry on a stale connection.
- **Fix:** A few attempts, exponential backoff with full jitter, a cap on total time, and respect for `Retry-After`.
- **Prove:** Fake a dependency that always fails. Assert the number of attempts and that the delays grow and vary.

### CALL-04 Retrying errors that cannot succeed
- **Severity:** medium
- **Find:** A retry on every exception or status, including validation errors, 401, 404 and bugs such as `TypeError`.
- **Breaks:** Load is wasted, the real error shows up late, and permanent failures look temporary.
- **Skip when:** The operation is eventually consistent and a 404 right after a create is expected.
- **Fix:** Retry connection errors, timeouts, 429 and 502/503/504 only. For writes, see IDEM-02.
- **Prove:** Return a 400 and assert exactly one attempt.

### CALL-05 Retries at several layers
- **Severity:** medium
- **Find:** An SDK that retries by itself, inside a retry helper, inside a job that is retried by its queue.
- **Breaks:** 3 × 3 × 5 attempts turn one failure into 45 calls during an outage.
- **Skip when:** The outer layer is a slow queue retry and the inner one is a single quick attempt.
- **Fix:** Retry at one layer, usually the one that knows the deadline. Turn the others off.
- **Prove:** Count the calls that reach a failing fake for one user request.

### CALL-06 Optional dependency takes down the main flow
- **Severity:** high
- **Find:** Email, analytics, recommendations, feature flags or audit calls awaited in a critical flow, where their error reaches the user.
- **Breaks:** The analytics vendor has an outage and nobody can check out.
- **Skip when:** The dependency really is required, such as an audit record that the law demands.
- **Fix:** Move it to a durable job, or use a short timeout and continue without it, logging and counting the miss.
- **Prove:** Make the optional dependency fail, then hang. Assert that the main flow succeeds in both cases.

### CALL-07 One slow dependency uses up shared capacity
- **Severity:** medium
- **Find:** Calls to an unreliable or slow dependency that share a thread pool, connection pool or worker group with critical work, with no concurrency limit or circuit breaker.
- **Breaks:** Even with timeouts, enough slow calls fill the pool, and unrelated requests wait.
- **Skip when:** Traffic to it is low compared with the pool, or its timeout is very short.
- **Fix:** A concurrency limit per dependency that rejects quickly when full. Add a circuit breaker if outages last minutes.
- **Prove:** Slow the dependency under load and assert that other endpoints keep their response time.

### CALL-08 Services that wait on each other
- **Severity:** high
- **Find:** Service A calls B while handling a request, and B calls A back (directly or through others) before it answers. Also two services that each need the other in order to start.
- **Breaks:** Under load, every worker in A waits for B, and every worker in B waits for A. Neither can recover alone, and after a full outage neither can start first.
- **Skip when:** The call back is asynchronous, through a queue or an event.
- **Fix:** Send the needed data with the first call, move the shared part to one owner, or turn one direction into an event.
- **Prove:** Limit both to one worker and send one request. It hangs.
