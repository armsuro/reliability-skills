# Load and resource limits

### LOAD-01 Query or response without a limit
- **Severity:** high
- **Find:** Queries with no `LIMIT` on tables that grow, `findAll`, whole files or exports read into memory, list endpoints without pagination, or a page size the client can set to anything.
- **Breaks:** It works with test data. After a year, one large customer's request uses all the memory and kills the process for everyone.
- **Skip when:** The table is small by nature, such as countries or plans.
- **Fix:** Page by key with a maximum size. Stream large exports.
- **Prove:** Seed far more rows than usual and assert that memory and response size stay bounded.

### LOAD-02 Unlimited parallel work
- **Severity:** high
- **Find:** `Promise.all`, `asyncio.gather` or a goroutine per item, over input whose size is not fixed.
- **Breaks:** 10,000 items open 10,000 connections. The pool, the file descriptors or the dependency gives out.
- **Skip when:** The input has a small fixed maximum.
- **Fix:** Use a concurrency limit (semaphore, worker pool, `p-limit`) or a bulk call.
- **Prove:** Pass a large input and assert the highest number of calls in flight.

### LOAD-03 Buffer or cache that only grows
- **Severity:** high
- **Find:** Module-level maps, lists, in-memory queues or listeners that gain entries and never lose them. Unbounded channels between a fast producer and a slow consumer.
- **Breaks:** Memory climbs for days until the process is killed, usually at peak traffic.
- **Skip when:** The keys come from a small fixed set.
- **Fix:** Set a maximum size with eviction or an expiry. For queues, block or reject when full.
- **Prove:** Add many distinct keys and assert that the size stays capped.

### LOAD-04 Connection or handle not returned
- **Severity:** high
- **Find:** A connection, client, file, cursor or stream that is acquired without `finally`, `with`, `defer` or similar. HTTP response bodies that are not read or closed. A new client or pool for each request.
- **Breaks:** Each error leaks one. Some hours after the errors begin, the pool is empty and every request waits.
- **Skip when:** The framework releases it when the request ends.
- **Fix:** Release in a construct that runs on every path. Create clients once and share them.
- **Prove:** Make the handler fail more times than the pool size, then assert that a normal request works.

### LOAD-05 Pools larger than the database allows
- **Severity:** medium
- **Find:** Pool size × processes × maximum replicas greater than the database's connection limit. Also a pool with no limit, or no timeout while waiting for a connection.
- **Breaks:** Autoscaling during a spike uses up the connections, so adding capacity causes the outage.
- **Skip when:** A connection proxy such as PgBouncer sits in between.
- **Fix:** Size the pool from the database limit, leaving room for deploys when old and new run together. Set a short acquire timeout.
- **Prove:** Work out the maximum from the config and compare it with the limit.

### LOAD-06 Blocking work on the event loop
- **Severity:** high
- **Find:** Synchronous HTTP, database, file or `sleep` calls inside `async` functions; heavy CPU work, huge JSON or slow regular expressions in Node or asyncio handlers.
- **Breaks:** One request freezes all the others in the process. Health checks time out and the platform restarts it.
- **Skip when:** It runs at startup, in a script, or in a thread or worker. FastAPI runs plain `def` handlers in a thread pool.
- **Fix:** Use the async client, or move the work to a thread, process or job.
- **Prove:** Call it alongside a trivial endpoint and assert that the trivial one stays fast.

### LOAD-07 Accepts more than it can handle
- **Severity:** medium
- **Find:** No limit on request body, upload, array length or requests in progress for expensive endpoints.
- **Breaks:** A single large or repeated request uses up memory or workers. In overload, requests queue until all of them time out.
- **Skip when:** A gateway in front enforces the limits.
- **Fix:** Limit the input size, limit concurrency on expensive work, and reject early with 413, 429 or 503.
- **Prove:** Send input over the limit and assert a quick rejection.

### LOAD-08 Cache expiry sends everyone to the database
- **Severity:** medium
- **Find:** A popular key that is expensive to compute, with a fixed expiry and no protection. Many keys that expire together.
- **Breaks:** The key expires at peak and hundreds of requests compute it at the same time.
- **Skip when:** The computation is cheap or the traffic is low.
- **Fix:** Let one caller compute while others wait or get the old value. Add jitter to expiry times.
- **Prove:** Expire the key, send many parallel requests, and assert one computation.

### LOAD-09 Query that gets slower as the table grows
- **Severity:** high
- **Find:** A filter, join or sort with no index that supports it; a function or cast around an indexed column; `OFFSET` paging; `COUNT(*)` per request; a query per item in a loop; a foreign key with no index on a table whose parent rows get deleted.
- **Breaks:** It takes 2ms in development. With 50 million rows it scans the table, holds its connection for seconds, and the pool runs out.
- **Skip when:** The table is small by nature, or it is a rare report on a replica.
- **Fix:** Add the matching index (safely: MIG-03), page by key, and load related rows in one query.
- **Prove:** Seed a realistic number of rows and check the plan with `EXPLAIN`.
