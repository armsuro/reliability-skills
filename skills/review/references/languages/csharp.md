# C# and .NET

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- `HttpClient` times out after 100s, which is usually too long.
- The standard resilience handler (`AddStandardResilienceHandler`) retries every method, POST included.
- SQL Server client: 30s command timeout, 100 connections in the pool.
- One `SaveChanges` is one transaction. Two calls are two transactions.
- An unhandled exception in a `BackgroundService` stops the host (.NET 6 and later).
- The host allows 30s for shutdown (5s before .NET 6).
- Hangfire retries a failed job 10 times.

## Look for
- `new HttpClient()` per request, which uses up sockets. Use `IHttpClientFactory` (LOAD-04)
- Automatic retries on POST without an idempotency key (IDEM-02)
- `.Result`, `.Wait()` or `GetAwaiter().GetResult()` in request code, which starves the thread pool (LOAD-06)
- `async void` outside UI event handlers: an exception ends the process (ERR-03)
- `_ = Task.Run(…)` for work that matters, often with a `DbContext` that is already disposed (JOB-04, ERR-03)
- `CancellationToken` not passed on; or a request's token passed to a write that must finish (CALL-02, ERR-05)
- Several `SaveChangesAsync` calls in one operation (DATA-01)
- Entities read, changed and saved without a `rowversion` or concurrency token (DATA-02), or `DbUpdateConcurrencyException` not handled (DATA-07)
- A service bus `Publish` next to `SaveChanges` with no outbox (DATA-04)
- `Task.WhenAll` over input of any size; `Channel.CreateUnbounded` (LOAD-02, LOAD-03)
- `ToListAsync()` without `Take` on tables that grow (LOAD-01)
- `ExecuteAsync` loops that ignore `stoppingToken` (LIFE-01)
- RabbitMQ consumers with `autoAck: true` (JOB-01)
- Nullable reference types off, or their warnings hidden with `!` (CODE-03)
- Deserialized objects used without checks: a missing JSON field becomes `null` even in a non-nullable property, unless it is `required` (CODE-02)
- `FirstOrDefault()` or `Find()` used without a check for null (CODE-04)
- Service cycles hidden with `Lazy<T>` or `IServiceProvider` (CODE-01)
- `double` for money instead of `decimal` (CODE-05)

## Simulate failures
WireMock.Net or a fake `HttpMessageHandler` that delays; Testcontainers (the EF in-memory provider has no real transactions or constraints); `Barrier` for races.
