# Azure

## Defaults
Defaults change, and accounts can have different limits. When a finding depends on one, check it.

- Zone redundancy is opt-in for most services, and needs certain tiers (INFRA-01).
- App Service: the front end stops waiting after 230s. Without "Always On", an idle app is unloaded, and its background work stops with it (INFRA-06, JOB-04).
- Functions on the Consumption plan: 5-minute timeout, 10 at most. Any HTTP response is still cut at 230s.
- Service Bus moves a message to the dead-letter queue after 10 deliveries. Nobody is told, so it needs an alert (OBS-01). A message lock lasts at most 5 minutes unless it is renewed (JOB-03).
- Storage queue triggers move a message to a poison queue after 5 attempts.
- Azure SQL drops connections during maintenance and scaling. Clients are expected to retry (INFRA-03).
- Spot VMs get about a 30s warning.

## Look for
- A new HTTP or database client per request, which uses up outbound (SNAT) ports (LOAD-04)
- App Service plans or container apps with one instance; databases without zone redundancy (INFRA-01)
- Cosmos DB: 429 responses not handled, one hot partition key, replace without an ETag check (CALL-03, INFRA-02, DATA-02)
- Timer triggers on work that can pass the plan's time limit (INFRA-06)
- Slot swaps where slot settings are not marked, so production gets staging config (LIFE-05, INFRA-08)
- Key Vault read on every request (INFRA-10)
