# Database and broker defaults

Starting points, not proof. Defaults change between versions and managed services change them
too, so when a finding depends on one, check it. Language and library defaults are in
[languages/](languages/), and platform defaults in [cloud/](cloud/).

| Item | Default |
|---|---|
| Postgres `statement_timeout`, `lock_timeout`, `idle_in_transaction_session_timeout` | Off |
| Postgres isolation | Read committed: lost updates are possible |
| Postgres `max_connections` | 100 |
| MySQL `lock_wait_timeout` (schema changes) | 1 year |
| MySQL InnoDB isolation | Repeatable read: lost updates are still possible |
| MySQL InnoDB lock wait timeout | 50s; rolls back the statement, not the transaction |
| MongoDB | Atomic per document; several documents need a transaction |
| Redis | No memory limit; writes since the last save can be lost in a crash |
| SQS | 30s visibility timeout; no dead-letter queue until you configure one |
| RabbitMQ | 30 minutes to acknowledge; no dead-letter exchange until you configure one |
| Kafka | At least once; order is kept only within a partition |
| gRPC | No deadline in most languages |
