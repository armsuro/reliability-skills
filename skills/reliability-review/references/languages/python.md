# Python

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- `requests` and `urllib` have no timeout. In `requests`, `timeout=` limits each read, not the total. `httpx`: 5s per phase. `aiohttp`: 5 minutes total.
- `boto3`: 60s connect and read, and it retries by itself.
- `tenacity`: a bare `@retry` retries every exception forever, with no wait.
- SQLAlchemy pool: 5 plus 10 overflow, 30s wait.
- Django commits each query by itself unless `ATOMIC_REQUESTS` or `atomic()` is used.
- Celery acknowledges before the task runs, with no time limit and no automatic retry. On Redis, an unacknowledged task is delivered again after 1 hour.
- `confluent-kafka` commits offsets automatically.
- Gunicorn kills a sync worker that is silent for 30s.

## Look for
- `requests` calls without `timeout=`; a `Session` does not add one (CALL-01)
- `requests`, `time.sleep` or a sync database driver inside `async def` (LOAD-06). FastAPI runs plain `def` handlers in threads
- `except Exception: pass` or `return None` (ERR-01, ERR-02). A bare `except:` also swallows cancellation and shutdown
- `asyncio.create_task(…)` whose result is not kept: it can be garbage-collected, and its error is lost (ERR-03, JOB-04)
- FastAPI `BackgroundTasks` for work that must happen (JOB-04)
- `asyncio.gather(*many)` with no semaphore (LOAD-02)
- Django `obj.count += 1; obj.save()` instead of `F()` or `select_for_update()` (DATA-02)
- `task.delay()` inside `atomic()`: the task can run before the commit, or after a rollback. Use `transaction.on_commit` (DATA-04)
- `get_or_create` without a unique constraint (DATA-05)
- Celery tasks that matter without `acks_late`, `task_reject_on_worker_lost` and a time limit (JOB-01, JOB-03)
- `pika` with `auto_ack=True` (JOB-01)
- `lru_cache(maxsize=None)` or a module-level dict keyed by user input (LOAD-03)
- `.all()` or `fetchall()` on tables that grow (LOAD-01)
- Import cycles that show up as `partially initialized module`, or that are hidden by imports inside functions (CODE-01)
- `json.loads` or `response.json()` used as a `TypedDict` or dataclass, which check nothing at run time. Pydantic does (CODE-02)
- `mypy` or `pyright` missing from CI, or `ignore_errors` and `Any` on important modules (CODE-03)
- `.first()`, `scalar_one_or_none()` or `dict.get()` used without a check for `None` (CODE-04)
- `float` for money instead of `Decimal` or whole cents (CODE-05)

## Simulate failures
`respx`, `responses` or a local socket server that never answers; `pytest` with Testcontainers; two threads and a `threading.Barrier` for races; `subprocess` with `send_signal(SIGTERM)`.
