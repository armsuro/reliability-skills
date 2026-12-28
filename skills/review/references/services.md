# Systems with many services

Read this when the scope has more than one service, or when a changed service calls, or is called
by, others. The worst failures here are between services, where no single code review sees them.

## 1. Map the services

Find them from deployment files, Compose files, Dockerfiles, workspace files, API definitions
(OpenAPI, protobuf, GraphQL), and catalogs such as `catalog-info.yaml`. For each service, note:

- **Called by**, and **calls** directly (HTTP, gRPC), with the timeout and the retries on each call
- **Sends and receives** messages: topic or queue, and the format
- **Stores** it writes to, and who else uses them
- **Copies**, and the critical flows it is part of

Get this from clients, addresses in config, and definitions. Do not read every file. Anything on
the far side of a call that is not in this repository is unknown, unless `.reliability/context.md`
describes it. Say so instead of guessing.

## 2. Choose what to review closely

Rank by harm: money, orders, sign-in and stored data first, then whatever most services depend on,
then the rest. Review up to 6 services closely in one run. List the others under "Not checked", with
the command that would review them. Do not ask which ones to choose: choose, and say why in a line.

With subagents, start one `reliability:reviewer` per service, up to 4 at a time. Give each one its
part of the map. Without subagents, go through them one by one.

## 3. Walk each critical flow across services

Follow the flow from the first request to the last effect, and check:

1. **Time:** does each call allow less time than its caller has left? (CALL-02)
2. **Retries:** multiply the attempts of all layers, service mesh included. (CALL-05)
3. **Loops:** does a service end up calling one that is waiting for it? (CALL-08)
4. **Length:** how many services must all work for this flow? Could any of them be optional, cached
   or moved to a message? (CALL-06)
5. **Half done:** if step 3 of 5 fails, who undoes or finishes steps 1 and 2? Which service owns
   that? (ERR-05, DATA-04)
6. **Repeats:** is the same business ID passed all the way, so that each service can recognize a
   repeat? (IDEM-01, IDEM-02)
7. **Contracts:** can each service be deployed or rolled back alone? (CHG-02)
8. **Sharing:** does a database, cache, cluster or quota used by several services let one of them
   take down the others? (INFRA-02)
9. **Tracing:** can one failed request be followed through all of them? (OBS-02)

## 4. Merge

The same cause in several services is one finding with all its locations. Name the one place to fix
it, such as a shared client or a template. Name the service that has to change, because it may
belong to another team.
