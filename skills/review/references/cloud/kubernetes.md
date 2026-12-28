# Kubernetes

## Defaults
Defaults change, and accounts can have different limits. When a finding depends on one, check it.

- 1 replica, no disruption budget, no resource requests or limits.
- 30s from SIGTERM to SIGKILL. A pod can still get new requests for a few seconds after SIGTERM, while its address is being removed.
- Probes: 1s timeout, 3 failures. Without a readiness probe, a pod gets traffic as soon as its container runs.
- A rollout that is stuck is reported after 10 minutes, but not rolled back.
- CronJobs may overlap (`concurrencyPolicy: Allow`). A failed Job is retried 6 times.
- `emptyDir` is deleted with the pod.

## Look for
- `replicas: 1`, or no `replicas` and no autoscaler, on a critical service; `strategy: Recreate` (INFRA-01, INFRA-08)
- No `topologySpreadConstraints` or anti-affinity, and no `PodDisruptionBudget`. A budget that allows no disruption blocks node upgrades (INFRA-02)
- No memory limit or request; a JVM or Node heap larger than the limit (INFRA-04)
- A liveness probe that checks the database, or that equals the readiness probe (LIFE-02)
- No `preStop` delay or drain on services behind a load balancer; a grace period shorter than the longest request (LIFE-01)
- Slow startup with a liveness probe and no `startupProbe`, which restarts forever (LIFE-03)
- Migrations in an init container of a deployment with several replicas (MIG-06)
- CronJobs that must not overlap without `concurrencyPolicy: Forbid`; no `startingDeadlineSeconds` (JOB-05)
- A database in the cluster with one pod, or on `hostPath` or `emptyDir` (INFRA-01, INFRA-07)
- `image: …:latest` (INFRA-08)
