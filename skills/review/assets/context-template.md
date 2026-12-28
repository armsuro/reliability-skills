# Reliability context

Copy this file to `.reliability/context.md` in your project and fill in what applies.
Delete the rest. The review reads it to judge severity and to avoid false alarms.

## Critical flows
<!-- What must never be lost, doubled or down. Example: checkout, payout, signup. -->

## Infrastructure facts
<!-- What the code does not show. Examples:
- Load balancer timeout: 60s
- Kubernetes termination grace period: 30s
- SQS visibility timeout: 120s, dead-letter queue after 5 receives
- RDS: Multi-AZ, backups kept 14 days
- Replicas: 6 to 20; Postgres max_connections: 200 -->

## Large or busy tables
<!-- Decides which migrations are dangerous. Example:
- orders: 80 million rows, 300 writes per second
- Postgres 16; migrations run as a separate job before the rollout -->

## Services around this one
<!-- What this repository cannot show. Example:
- Called by: web gateway (gives up after 10s, retries twice), mobile app
- Calls: payments-api (owner: team Pay; accepts Idempotency-Key; p99 is 1.2s)
- Sends: topic orders.v1, read by shipping and analytics -->

## Shared rules
<!-- A folder with your company's rules, if they are not in .reliability/rules. -->

## Accepted risks
<!-- What the review should not report, and why.
- JOB-04 in analytics/track.py: losing some events on a deploy is fine. -->
