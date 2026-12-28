# Rust

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- `reqwest` has no total timeout.
- `sqlx` pool: 10 connections, 30s wait. A transaction that is dropped rolls back.
- A panic in a `tokio::spawn` task ends only that task, and it is seen only by whoever awaits the `JoinHandle`.
- A future that is dropped stops at its last `.await`. This happens in `select!`, in `timeout`, and in handlers when the client disconnects.

## Look for
- `reqwest::get` or `Client::new()` without `.timeout()` (CALL-01)
- Handlers with several steps that must all happen, but can be dropped at any `.await`. Move the work to a task that is tracked or a durable job (DATA-01, ERR-05)
- `tokio::spawn` whose handle is dropped, for work that matters (JOB-04, ERR-03)
- `let _ =` or `.ok()` on a `Result` from a write; `unwrap_or_default()` on a failed call (ERR-01, ERR-02)
- `unwrap()` or `expect()` on network, database or user data (ERR-03)
- A `std::sync::Mutex` that a panic can poison; any lock held across a network `.await` (ERR-06, DATA-03)
- `std::thread::sleep`, `std::fs` or heavy CPU work in async code, instead of `spawn_blocking` (LOAD-06)
- `unbounded_channel`; `join_all` over input of any size, instead of `buffer_unordered(n)` (LOAD-02, LOAD-03)
- `axum::serve` without `with_graceful_shutdown` (LIFE-01)
- `as` casts that cut numbers off without an error, instead of `try_from` (CODE-05)
- `#[serde(default)]` on fields that must be present (CODE-02)
- `Arc` cycles with no `Weak`, which are never freed (LOAD-03)
- `_ =>` arms that ignore new variants of an important enum (CODE-04)

## Simulate failures
`wiremock` with a delay; `tokio::time::pause` for timeouts; `tokio::sync::Barrier` for races; Testcontainers.
