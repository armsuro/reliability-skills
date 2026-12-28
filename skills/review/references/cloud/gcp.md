# Google Cloud

## Defaults
Defaults change, and accounts can have different limits. When a finding depends on one, check it.

- Cloud SQL runs in one zone unless `availability_type = "REGIONAL"` (INFRA-01).
- Cloud Run gives a container CPU only while it handles a request, unless instance-based billing is on. Work after the response stalls (JOB-04).
- Cloud Run: 5-minute request timeout, up to 80 requests at once per instance, and 10s from SIGTERM to SIGKILL (LIFE-01, INFRA-06).
- Pub/Sub delivers at least once. The ack deadline is 10s, though client libraries extend it. Unacknowledged messages are kept for 7 days, and there is no dead-letter topic until you add one.
- Event-driven Cloud Functions do not retry unless retries are turned on.
- Spot VMs get a 30s warning.

## Look for
- Cloud Run with no `max_instances` in front of Cloud SQL: instances × pool size against the connection limit (INFRA-05)
- Files written to the container's disk, which uses its memory and is lost (LIFE-04, INFRA-04)
- Pub/Sub push endpoints that answer 200 before the work is stored (JOB-01, ERR-04)
- Subscriptions without a `dead_letter_policy` or `retry_policy` (JOB-02)
- GKE clusters in one zone; one-zone node pools (INFRA-01, INFRA-02)
- Firestore: read then `set` outside a transaction (DATA-02); one document that gets all the writes (INFRA-02)
- Cloud SQL without `backup_configuration`, point-in-time recovery or `deletion_protection` (INFRA-07)
