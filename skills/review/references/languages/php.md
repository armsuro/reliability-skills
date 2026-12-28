# PHP

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- cURL and Guzzle have no total timeout. Laravel's `Http` client: 30s.
- On Linux, `max_execution_time` does not count time spent waiting on the network or the database.
- Laravel `queue:work`: 1 attempt and a 60s timeout. `retry_after` is 90s, and it must stay longer than the job timeout.
- Laravel dispatches jobs at once, even inside an open transaction, unless `after_commit` is set.
- With PHP-FPM, each slow call holds a whole worker, and `pm.max_children` limits how many there are.

## Look for
- cURL without `CURLOPT_TIMEOUT` and `CURLOPT_CONNECTTIMEOUT`; Guzzle without `timeout`; `file_get_contents` on a URL (CALL-01)
- `curl_exec` or `Http::` results used without checking for an error or a failed status; `@` in front of a call (ERR-01, ERR-02)
- Jobs or events dispatched inside `DB::transaction` without `afterCommit` (DATA-04)
- HTTP calls inside `DB::transaction` (DATA-03)
- `$model->stock -= 1; $model->save()` instead of a conditional `decrement` or `lockForUpdate` (DATA-02)
- `firstOrCreate` or `updateOrCreate` without a unique index (DATA-05)
- Queued jobs without `$tries`, `$backoff` and `failed()`; a job `$timeout` longer than `retry_after`, which runs it twice (JOB-02, JOB-03)
- Scheduled commands without `withoutOverlapping()`, and `onOneServer()` when there are several servers (JOB-05)
- `Model::all()` or `get()` on tables that grow, instead of `chunkById` or `cursor` (LOAD-01)
- Static or singleton state under Octane, Swoole or RoadRunner, where it survives between requests (LOAD-03, LIFE-04)
- Long-running workers without `pcntl` signal handling, or not restarted on deploy (LIFE-01, CHG-02)
- Files without `declare(strict_types=1)`, where `"12abc"`-like input is converted or fails late (CODE-03). PHPStan or Psalm missing from CI
- `json_decode` without `JSON_THROW_ON_ERROR`: bad input becomes `null` (ERR-02, CODE-02)
- `find()` or `first()` used without a check for null (CODE-04)
- Services that need each other in their constructors, which recurse until memory runs out (CODE-01)
- `float` for money (CODE-05)

## Simulate failures
Guzzle `MockHandler` or `Http::fake` with a `ConnectionException`; a real MySQL or Postgres for locks; two processes for races, since one test process cannot show them.
