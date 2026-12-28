# Ruby

## Defaults
Defaults change between versions. When a finding depends on one, check the installed version.

- `Net::HTTP`: 60s to connect and 60s per read, and it retries idempotent requests once by itself.
- Sidekiq: 25 retries over about 3 weeks. On shutdown it waits 25s, then puts unfinished jobs back. A job in progress is lost if the process is killed outright.
- Active Job does not retry unless `retry_on` is set.
- `save` and `update` return `false` on failure. `save!` and `update!` raise.
- `validates :x, uniqueness: true` is only a query before the write, not a constraint.

## Look for
- HTTP clients without open and read timeouts (CALL-01). `Timeout.timeout` around them can interrupt code at any point and leave a connection in a bad state
- `save` or `update` whose result is ignored (ERR-01)
- `rescue => e` that returns `nil` or `[]`; `rescue Exception`, which also catches shutdown (ERR-01, ERR-02)
- Jobs enqueued in `after_save` or `after_create`, or inside a transaction, instead of `after_commit`. Newer Rails versions can delay them (DATA-04)
- HTTP calls or mail sent in model callbacks, which run inside the transaction (DATA-03)
- `record.count += 1; record.save` instead of `with_lock`, `lock_version` or `update_all` with a condition (DATA-02)
- `find_or_create_by` or a uniqueness validation without a unique index (DATA-05)
- Jobs that are not safe to run twice (IDEM-03)
- `Model.all.each` instead of `find_each` (LOAD-01)
- More Puma or Sidekiq threads than connections in the database pool (LOAD-05)
- `Thread.new` for work that matters (JOB-04)
- Migrations that add an index without `algorithm: :concurrently`, (MIG-03), or remove a column that running code has cached (CHG-01)
- `find_by` or `first` used without a check for `nil`; `&.` chains that turn an error into a silent `nil` (CODE-04, ERR-02)
- `JSON.parse` output or `params` used without checking types (CODE-02)
- Circular `require` or constants that depend on load order; `zeitwerk:check` in CI finds many of them (CODE-01)
- `Float` for money instead of `BigDecimal` or whole cents (CODE-05)

## Simulate failures
WebMock `to_timeout`; Sidekiq `perform_inline` called twice; threads with separate connections and transactional tests turned off for races.
