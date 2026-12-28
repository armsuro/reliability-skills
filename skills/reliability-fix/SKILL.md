---
name: reliability-fix
description: Fixes reliability bugs in backend code and proves each fix with a test that simulates the failure (timeout, crash, duplicate, race). Use after a reliability review, or when asked to add timeouts, retries, idempotency, an outbox, graceful shutdown or similar, or to fix duplicated, lost or stuck work.
argument-hint: "[finding numbers | description of the problem]"
---

# Reliability fix

Make the failure happen in a test, make the smallest change that handles it, then show that
the test passes.

## Protect live systems

The project may be in production. Work only in the working copy and on throwaway local systems:

- Before you run a test, check where it connects. If the config points to anything but a local or
  test address, do not run it. Give the test its own database or a fake.
- Never deploy, apply infrastructure, push, or run a migration outside a local database that you
  started. Hand those over as steps for a person.
- Keep each fix small enough to review and roll back on its own. Do not reformat or refactor nearby
  code. If a fix changes what callers see, put it behind the project's feature flags if it has them.
- Use the project's own test command. Do not add a dependency if the project can do without it.
- If the fix belongs in another team's service, write down the exact change for them, and protect
  this side as well as you can.

## 1. Choose what to fix

Use the findings from the review in this conversation, or the problem the user described. If
there are neither, run the `reliability-review` skill first. With no selection, fix the
critical and high findings, worst first. Read the current code before each fix, because a
finding may be out of date or wrong. If it is wrong, say so and skip it.

The matching rule has the fix and the proof. Rules live in
`../reliability-review/references/rules/`, relative to the directory that holds this file. The
files in `../reliability-review/references/languages/` name the test tools for each language.

## 2. Settle the decisions that are not yours

Choose sensible values yourself and state them (a timeout, a retry count). Ask first when
the choice changes the product or is hard to undo:

- whether to fail open or fail closed when a dependency is down
- new infrastructure, such as a queue, a dead-letter queue or a table
- a migration on existing data
- a change to cloud resources, because of cost or because the tool may replace them. Never apply it yourself
- a change to a public API or a message format

## 3. For each finding

1. **Write the failing test.** Simulate the real failure, using the project's own test tools:

   | Failure | How to simulate it |
   |---|---|
   | Slow dependency | Local server that accepts and never answers; assert the call gives up in time |
   | Succeeded but timed out | Fake that records the effect, then raises a timeout |
   | Crash between steps | Raise from the second step, then run the flow again from the start |
   | Duplicate | Call the handler twice with the same input; assert one effect |
   | Race | Two real connections with a barrier between read and write |
   | Shutdown | Start the process, begin work, send SIGTERM; assert the work is finished or redelivered |
   | Migration on a busy table | Seed many rows, hold a transaction open, keep writing during the migration; assert how long the writes wait |
   | Unhandled rejection | Reject inside it in a child process; assert that the process survives, or exits with the error recorded |

   Races, constraints and transactions need the real database engine. A mock cannot show them.
2. **Run it and see it fail** for the reason in the finding. If it passes, the finding may be
   wrong: look again before you change any code.
3. **Make the smallest fix.** Use what the project already has before you add a library. Fix
   the shared client or helper if every caller has the problem.
4. **Run the new test and the existing tests.**
5. **Check that the fix does not add a new failure.** A retry needs idempotency, a cap and
   jitter. A timeout needs a caller that handles it. A lock needs an expiry. A queue needs a
   limit and a dead-letter path.

If the test cannot run here, write it anyway and say that it was not run.

## 4. Report

For each finding: what changed and where, the values you chose, and the test with its result
before and after. Then list what is still open, including anything that must happen outside
the code, such as a migration, a queue setting or an alert.
