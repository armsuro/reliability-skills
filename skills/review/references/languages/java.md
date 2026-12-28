# Java and Kotlin

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- `java.net.http.HttpClient` and a plain `RestTemplate` have no timeout. OkHttp: 10s connect, read and write, and no limit on the whole call.
- JDBC has no query timeout. HikariCP: 10 connections, 30s wait.
- Spring `@Transactional` rolls back on unchecked exceptions only. A checked exception commits.
- Spring Boot keeps a database connection for the whole request (`spring.jpa.open-in-view` is on).
- Spring Boot's async executor has an unlimited queue.
- The Kafka consumer commits automatically in the plain client, and leaves the group after 5 minutes without a poll.
- Spring Kafka retries a failed record 9 times without delay, then logs it and moves on. There is no dead-letter topic until you add one.

## Look for
- HTTP clients built without connect and read timeouts; `WebClient` without a response timeout (CALL-01)
- `@Transactional`, `@Async`, `@Retryable` or `@Cacheable` on a private method, or called from the same class: the annotation does nothing (DATA-01, CALL-03)
- `@Transactional` methods that throw checked exceptions without `rollbackFor`, or that catch the error and return normally (DATA-01)
- HTTP calls or `kafkaTemplate.send` inside `@Transactional` (DATA-03, DATA-04)
- Entities loaded, changed and saved without `@Version` or a lock (DATA-02)
- `Executors.newFixedThreadPool` (unlimited queue) and `newCachedThreadPool` (unlimited threads) (LOAD-02, LOAD-03)
- `CompletableFuture` whose result nobody reads; `parallelStream` for blocking calls (ERR-03, CALL-07)
- `scheduleAtFixedRate` tasks that can throw: one exception stops all later runs silently (JOB-05, OBS-03)
- `@Scheduled` in a service with several replicas and no shared lock (JOB-05)
- `catch (InterruptedException e) {}` without restoring the interrupt (LIFE-01, ERR-01)
- `findAll()` on tables that grow; streams and connections outside try-with-resources (LOAD-01, LOAD-04)
- Kotlin: `GlobalScope.launch` (JOB-04); `runCatching` or `catch (e: Exception)` that swallows `CancellationException` (ERR-01); blocking calls on a coroutine dispatcher (LOAD-06)
- Bean cycles hidden with `@Lazy` or `spring.main.allow-circular-references=true` (CODE-01)
- Request and message classes without `@Valid` and constraints (CODE-02)
- `Optional.get()` without a check; Kotlin `!!` and values from Java that may be null (CODE-04)
- `double` for money instead of `BigDecimal` or whole cents (CODE-05)
- Unchecked casts and raw types on important data (CODE-03)

## Simulate failures
WireMock with fixed delays and connection resets; Testcontainers; Awaitility; a `CountDownLatch` or `CyclicBarrier` for races.
