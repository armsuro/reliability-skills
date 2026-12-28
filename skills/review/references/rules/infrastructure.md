# Single points of failure and cloud setup

Use these when the scope has infrastructure files (Terraform, CloudFormation, CDK, Pulumi, Helm,
Kubernetes, Compose, serverless config) or code that uses a cloud SDK. If the setup is not in the
repository, do not guess: list the question under "Not checked". Weigh severity by the flow that
stops, and do not ask for redundancy in development environments or internal tools.

### INFRA-01 One copy of something a critical flow needs
- **Severity:** critical
- **Find:** `replicas: 1` or one instance; a database or cache in one zone or with no standby; one NAT gateway for all zones; one broker node; one worker that owns all of a job; a single region, where the project promises more.
- **Breaks:** That machine or zone has a problem, or just gets maintenance, and the entire flow stops until someone rebuilds it.
- **Skip when:** The provider makes the service redundant by itself, or the downtime is accepted in `.reliability/context.md`.
- **Fix:** At least two copies in different zones with automatic failover. Where only one can run, such as a scheduler, use a leader lock and a fast automatic restart.
- **Prove:** Stop the one copy and send a request.

### INFRA-02 Copies that fail together
- **Severity:** high
- **Find:** Replicas with no spread over nodes and zones; no disruption budget; all capacity on spot instances; every service sharing one database, cache, cluster or account limit; a fallback that uses the same dependency as the main path.
- **Breaks:** There are three replicas, all on the node that is being drained. Or one heavy report on the shared database stops every service.
- **Skip when:** The platform spreads them by itself, and what they share is itself redundant and has spare capacity.
- **Fix:** Spread over zones, set a disruption budget, keep a base of on-demand capacity, and give critical flows their own resources.
- **Prove:** Drain one node, or block one zone, and assert that the service still answers.

### INFRA-03 Failover that the application does not survive
- **Severity:** high
- **Find:** Clients that cache the database address or keep dead connections; no reconnect; writes sent to a read-only replica after a switch; no retry for the seconds when there is no primary.
- **Breaks:** The standby takes over in a minute as designed. The application keeps using the old address and stays down until it is restarted.
- **Skip when:** A proxy or the driver handles the switch.
- **Fix:** Set a connect timeout and a maximum connection age, check connections before use, respect DNS lifetimes, and retry the whole transaction where that is safe.
- **Prove:** Trigger a failover in staging and measure how long until writes work.

### INFRA-04 Memory or CPU not sized
- **Severity:** medium
- **Find:** Containers with no requests or limits; a runtime heap larger than the container's limit; worker counts taken from the CPU count of the host; burstable instances under constant load.
- **Breaks:** The process is killed for memory in the middle of its work, or one service starves its neighbors.
- **Skip when:** The platform assigns fixed resources to each instance.
- **Fix:** Set requests from measured use and a memory limit with room to spare. Tell the runtime about the limit.
- **Prove:** Load it to its expected peak, and check for restarts and CPU throttling.

### INFRA-05 Scaling out breaks what is behind it
- **Severity:** high
- **Find:** Functions or autoscaled services with no maximum, in front of a database or an API with a fixed limit. Also a maximum that the account's quota does not allow.
- **Breaks:** Traffic doubles, 500 new instances open connections, and the database refuses everyone. Or scaling stops at a quota that nobody knew about.
- **Skip when:** A proxy pools the connections and the maximum was worked out.
- **Fix:** Cap concurrency from what the backend can take. Put a queue or a connection proxy between them. Check the quotas.
- **Prove:** Work out maximum instances × connections and compare it with the limit. Then load test.

### INFRA-06 Time limits that do not fit together
- **Severity:** high
- **Find:** Compare the limits along the path: client, CDN, gateway, load balancer, function or container, database. Also a queue lease shorter than the function's limit, or a platform limit shorter than the job.
- **Breaks:** The gateway gives up at 29s and the client tries again, while the first request still runs. Or the platform kills the job at its limit, every time, at the same point.
- **Skip when:** Each inner limit is shorter than the one outside it.
- **Fix:** Make limits shorter toward the inside. Move work that is longer than the shortest limit to a queue.
- **Prove:** Make the innermost step slow and check which layer gives up first.

### INFRA-07 Data with no way back
- **Severity:** critical
- **Find:** Databases, buckets or volumes with no backups, no deletion protection, or no final snapshot on delete. A config change that makes the tool replace a stateful resource. Backups that can be deleted with the same credentials, or that were never restored.
- **Breaks:** A wrong migration, a renamed resource or one command deletes the data for good.
- **Skip when:** The data can be rebuilt from another source in an acceptable time.
- **Fix:** Point-in-time recovery, deletion protection, versioned buckets, a second account or region for critical data, and a restore exercise on a schedule.
- **Prove:** Restore the latest backup to a new instance and time it.

### INFRA-08 Bad release reaches every copy
- **Severity:** high
- **Find:** A rollout with no health check to stop it; an old version removed before the new one is ready; no automatic rollback; images tagged `latest`; one config or flag change that applies everywhere at once.
- **Breaks:** A version that cannot start replaces all the good ones.
- **Skip when:** The platform's default keeps the old copies until the new ones are ready, and readiness is meaningful.
- **Fix:** Roll out in steps with real readiness checks, stop and roll back on failure, and use fixed versions.
- **Prove:** Deploy a version that fails at startup and assert that users see no errors.

### INFRA-09 Something that expires with nobody watching
- **Severity:** high
- **Find:** Certificates renewed by hand; long-lived tokens and API keys; rotated secrets that the process reads only at startup; disks with no autogrow or alert.
- **Breaks:** Everything works for a year and then stops at once, often at night.
- **Skip when:** The platform renews it and the application picks up the new value without a restart.
- **Fix:** Renew automatically, reload secrets while running, and alert well before the end.
- **Prove:** Rotate the secret in staging and assert that the service keeps working.

### INFRA-10 Cloud control or secret service on the request path
- **Severity:** medium
- **Find:** Calls in each request to a secret manager, parameter store, identity provider metadata, or an API that creates or describes resources.
- **Breaks:** These services have low rate limits. At peak they start to refuse calls, and every request fails with them.
- **Skip when:** The value is cached with an expiry, and the old value is used if a refresh fails.
- **Fix:** Load at startup, refresh in the background, and keep the last good value.
- **Prove:** Block the service after startup and assert that requests still work.
