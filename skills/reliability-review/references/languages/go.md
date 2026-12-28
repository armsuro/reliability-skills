# Go

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- `http.Get`, `http.DefaultClient` and `&http.Client{}` have no timeout.
- `http.Server` and `http.ListenAndServe` have no read, write or idle timeout.
- `database/sql` has no limit on open connections, and keeps only 2 idle.
- `net/http` recovers a panic in a handler, but not in a goroutine that the handler starts.
- `kafka-go` `ReadMessage` with a consumer group commits by itself. `FetchMessage` does not.

## Look for
- Clients without `Timeout` and requests built without a context deadline (CALL-01)
- `context.Background()` or `context.TODO()` in a request path; `Query` or `Exec` instead of `QueryContext` or `ExecContext` (CALL-02)
- A goroutine that uses `r.Context()` after the handler returns: it is cancelled at once (JOB-04)
- Writes that must finish but use `r.Context()`, so a client that disconnects stops them halfway. Use `context.WithoutCancel` with its own timeout (DATA-01, ERR-05)
- `go func()` with no recover, no limit and nobody waiting for it (ERR-03, LOAD-02, JOB-04). Prefer `errgroup` with `SetLimit`
- `_ =`, ignored `err`, or `err` shadowed with `:=` (ERR-01). Also `rows.Err()` not checked after a loop, which makes a partial read look complete (ERR-02)
- `resp.Body` or `rows` not closed; `defer` inside a long loop (LOAD-04)
- `Begin` without `defer tx.Rollback()`; queries on `db` instead of `tx` inside the transaction (DATA-01, LOAD-04)
- A goroutine blocked forever on a channel that nobody reads after an early return (LOAD-03)
- A map written by several goroutines without a lock: this ends the process (ERR-03)
- A mutex held during a network call (DATA-03)
- `main` returning as soon as `ListenAndServe` does. `Shutdown` makes it return at once, so `main` must wait for `Shutdown` itself (LIFE-01)
- `log.Fatal` or `os.Exit` after startup, which skips every `defer` (LIFE-01, ERR-06)
- `v := x.(T)` without `ok`; writes to a nil map; nil pointers from a lookup whose "not found" was ignored: each one panics (CODE-04)
- `json.Unmarshal` into a struct with no validation: a missing field becomes a zero value with no error (CODE-02)
- `map[string]any` or `interface{}` for IDs from JSON, which turns numbers into `float64` (CODE-05)
- `go vet` or `staticcheck` missing from CI (CODE-03). Import cycles do not compile, but an `init()` that depends on another package's state is still fragile

## Simulate failures
`httptest.Server` with a handler that blocks; `go test -race`; goroutines released together by closing a channel; Testcontainers; `goleak` for leaked goroutines.
