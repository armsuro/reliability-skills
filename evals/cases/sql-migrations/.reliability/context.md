# Reliability context

## Large or busy tables
- `orders`: 90 million rows, about 400 writes per second, day and night
- `events`: 600 million rows, insert only. Its only index so far is the primary key. No query uses
  `order_id` yet
- `countries`: 249 rows, never changes

## Infrastructure facts
- Postgres 16. Each file in `migrations/` runs in one transaction, unless its first line is `-- no-transaction`.
- Migrations run once, as a separate job, before the rollout.
