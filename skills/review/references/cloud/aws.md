# AWS

## Defaults
Defaults change, and accounts can have different limits. When a finding depends on one, check it.

- RDS runs in one zone unless Multi-AZ is on. Failover changes the DNS name's target, usually within one or two minutes, and drops all connections (INFRA-01, INFRA-03).
- In Terraform, `aws_db_instance` has `backup_retention_period` 0, `deletion_protection` false and `multi_az` false (INFRA-07).
- Lambda: 3s timeout, 15 minutes at most, and 1,000 concurrent executions for the whole account and region.
- API Gateway stops waiting after 29s. ALB: 60s idle timeout, and 300s to drain a target.
- Lambda retries async events twice, then drops them unless there is a destination or a dead-letter queue.
- SQS with Lambda: the whole batch is retried unless `ReportBatchItemFailures` is on. AWS advises a visibility timeout of at least 6 times the function's timeout.
- Kinesis and DynamoDB streams with Lambda: a failing record blocks its shard until it expires, unless retries are limited.
- EventBridge retries for 24 hours, then drops the event unless there is a dead-letter queue.
- ECS: the deployment circuit breaker is off. A task has 30s to stop.
- An Auto Scaling group replaces only instances that fail EC2 checks, unless load balancer health checks are on.
- Spot instances get a 2-minute warning.

## Look for
- One `aws_nat_gateway` for subnets in several zones; subnets in only one zone; ElastiCache with no replica or automatic failover; `desired_count = 1` (INFRA-01)
- Lambda with no `reserved_concurrent_executions` in front of RDS without RDS Proxy (INFRA-05)
- SQS queues without a `redrive_policy`; a visibility timeout below the function's timeout (JOB-02, JOB-03)
- A Lambda that calls itself, or writes to the bucket or queue that triggers it, which loops without end (LOAD-02)
- Work started in a Lambda after the response, which is frozen (JOB-04)
- DynamoDB: `UnprocessedItems` ignored after a batch call (JOB-07); `Scan`, or a single page read as if it were the full result (LOAD-01, ERR-02); one hot partition key (INFRA-02); read then `PutItem` with no condition (DATA-02)
- `skip_final_snapshot = true`, or a changed argument that forces a new database (INFRA-07)
- `t` instance types or `gp2` disks under constant load, which run out of credits (INFRA-04)
- Secrets Manager or SSM called in every request or cold start (INFRA-10)
