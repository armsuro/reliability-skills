# Startup, shutdown and health

A process is stopped on every deploy, scale-down and node change. This is routine, not an
exception.

### LIFE-01 Work is cut off on shutdown
- **Severity:** high
- **Find:** Servers or workers with no SIGTERM handling; `process.exit()` in the handler; a container whose command runs through a shell, so that the signal never arrives; a drain longer than the platform's grace period.
- **Breaks:** Each deploy drops requests and leaves jobs half done.
- **Skip when:** The framework or server handles the signal and drains by default. Check that it receives it.
- **Fix:** On SIGTERM, fail readiness, stop accepting, finish the work in progress within a limit, close the pools, then exit.
- **Prove:** Start a slow request, send SIGTERM, and assert that it completes and the process exits.

### LIFE-02 Liveness check depends on something else
- **Severity:** high
- **Find:** A liveness probe that queries the database, a cache or another service.
- **Breaks:** The database has a slow minute. The platform restarts every replica at once, and a short slowdown becomes an outage.
- **Skip when:** It is the readiness probe, and removing the instance from traffic is what you want.
- **Fix:** Liveness only shows that the process responds. Dependencies belong in readiness, and only those without which no request can be served.
- **Prove:** Stop the database and assert that liveness still passes.

### LIFE-03 Gets traffic before it is ready
- **Severity:** medium
- **Find:** No readiness check, a check that always returns OK, or a server that listens before its config, connections or caches are loaded.
- **Breaks:** The first requests after each deploy or scale-up fail.
- **Skip when:** Startup finishes before the port opens.
- **Fix:** Open the port, or report ready, only after initialization has succeeded.
- **Prove:** Slow the initialization down and assert that readiness fails until it is done.

### LIFE-04 State kept only in this process
- **Severity:** high
- **Find:** Sessions, rate limits, locks, uploads, progress or idempotency keys in memory or on local disk, in a service that restarts or has several replicas.
- **Breaks:** The next request reaches another replica and the state is not there. A deploy erases it.
- **Skip when:** It is a cache that can be rebuilt, or the service runs as one instance by design with durable storage.
- **Fix:** Move it to a shared store.
- **Prove:** Run two instances and alternate the requests between them.

### LIFE-05 Bad config is found by a user
- **Severity:** medium
- **Find:** Environment variables read during requests, or a missing value replaced by a default such as `localhost` or an empty key.
- **Breaks:** The deploy looks healthy. The first payment fails, or data goes to the wrong place.
- **Skip when:** The default is safe in production.
- **Fix:** Read and validate all config at startup, and refuse to start when it is wrong. The rollout then stops by itself.
- **Prove:** Remove a required variable and assert that the process does not start.

### LIFE-06 Server closes connections before the proxy does
- **Severity:** medium
- **Find:** A server keep-alive timeout shorter than the idle timeout of the load balancer in front. Node's default is 5s, and an AWS ALB uses 60s.
- **Breaks:** The proxy reuses a connection that the server is just closing. A small share of requests fail with 502, at random.
- **Skip when:** There is no proxy that keeps connections open.
- **Fix:** Set the server's keep-alive timeout a few seconds above the proxy's idle timeout.
- **Prove:** Compare the two settings.
