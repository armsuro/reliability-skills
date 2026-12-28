# JavaScript and TypeScript (Node, Bun, Deno)

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- `fetch` in Node waits 300s for headers and 300s between body chunks. `axios` has no timeout.
- `pg` pool: 10 connections, and callers wait forever for a free one. `mysql2` pool: 10, with an unlimited wait queue.
- `ioredis` queues commands in memory while disconnected.
- Prisma interactive transactions stop after 5s.
- BullMQ: 1 attempt, so no retry. A job whose lock is lost (30s) runs again.
- AWS SDK v3 makes 3 attempts by itself.
- HTTP server: 5s keep-alive, which is shorter than most load balancers (LIFE-06).
- An unhandled rejection ends the process.

## Look for
- `fetch` without `signal: AbortSignal.timeout(ms)`; `axios` without `timeout` (CALL-01)
- `items.forEach(async …)`, promises with no `await`, `async` event listeners (ERR-03)
- Async handlers in Express 4 without a wrapper; Express 5 forwards rejections (ERR-03)
- `pool.on('error')` missing for `pg`: an idle connection that drops ends the process (ERR-03)
- `a.pipe(b)` instead of `pipeline(a, b)`, which loses errors and leaks streams (ERR-03, LOAD-04)
- `Promise.all` over data of any size (LOAD-02). It also rejects on the first error while the others keep running (JOB-07)
- `pool.query('BEGIN')`: each query may use a different connection, so there is no transaction. Use one client (DATA-01)
- Queries inside a transaction callback that use the global client instead of `tx` (DATA-01)
- `pool.connect()` without `release()` in `finally` (LOAD-04)
- `setInterval(async …)` that can overlap itself (JOB-05)
- Work started after the response, which serverless platforms freeze or drop (JOB-04)
- Module-level `Map` or object used as a cache (LOAD-03)
- `readFileSync`, `execSync`, large `JSON.parse` or slow regular expressions in handlers (LOAD-06)
- `npm start` as the container command, which may not pass on SIGTERM; NestJS without `enableShutdownHooks()` (LIFE-01)
- `.then()` with no `.catch()`; a promise started early and awaited only after another `await`, so that its rejection has no handler yet; `new Promise(async …)` (ERR-03)
- `process.on('unhandledRejection')` or `'uncaughtException'` that only logs (ERR-07)
- Import cycles, often through `index.ts` files: `madge --circular` or the `import/no-cycle` lint rule finds them. NestJS `forwardRef` (CODE-01)
- `as Type` on `req.body`, `response.json()`, `JSON.parse` or `process.env` (CODE-02)
- `strict` off, or a build with esbuild, swc, tsx or Node's type stripping and no `tsc --noEmit` in CI. The lint rules `no-floating-promises` and `no-misused-promises` catch most of ERR-03 (CODE-03)
- `rows[0].x` or `.find(…).x` with no check; `noUncheckedIndexedAccess` finds these (CODE-04)
- `bigint` columns: `pg` returns strings, and `Number(…)` rounds above 2^53 (CODE-05)

## Simulate failures
A `node:http` server that never answers, `undici` MockAgent, `nock` or `msw`; Testcontainers for a real database; `child.kill('SIGTERM')` for shutdown.
