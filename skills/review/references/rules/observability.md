# Noticing failures

Report these only for flows where a silent failure does real harm. Do not ask for logging in general.

### OBS-01 Critical failure leaves no signal
- **Severity:** medium
- **Find:** A fallback, a dropped message, retries that ran out, a dead-letter queue or a skipped record in an important flow, with no error log, metric or alert.
- **Breaks:** The system keeps "working" for weeks, and a customer is the first to notice.
- **Skip when:** The error goes on to a handler that records it.
- **Fix:** Emit one log line and one counter where the decision is made, and alert on the rate.
- **Prove:** Trigger the path and assert that the counter goes up.

### OBS-02 Failure cannot be traced to a record
- **Severity:** medium
- **Find:** Errors logged without the order, user, message or request ID; the original exception lost when it is wrapped; no correlation ID passed to jobs.
- **Breaks:** You know that 40 payments failed, but not which ones, so they cannot be repaired.
- **Skip when:** The logger or tracing adds the context automatically.
- **Fix:** Log the business ID and the cause. Pass a correlation ID through calls and messages. Leave out secrets and personal data.
- **Prove:** Fail one item and find it from the log alone.

### OBS-03 Work can stop without anyone knowing
- **Severity:** medium
- **Find:** Consumers, relays or scheduled jobs that are monitored only by their errors.
- **Breaks:** A worker that hangs or never starts produces no errors. The queue grows quietly.
- **Skip when:** The platform already alerts on the age of the queue or on missed runs.
- **Fix:** Alert on the age of the oldest waiting item and on the time since the last success.
- **Prove:** Stop the worker and assert that the alert condition becomes true.
