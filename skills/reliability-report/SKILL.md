---
name: reliability-report
description: Creates a detailed, self-contained HTML report of a reliability review, with severity, code excerpts, failure chains, fixes, a fix plan and single points of failure. Use when asked for a reliability report, an HTML report, or something to share with a team, a manager or an architecture review. Runs the review first if there is none yet.
argument-hint: "[path | all | map | base branch | report.json]"
---

# Reliability report

Turn a reliability review into one HTML file that a team can open, search, print and share.
A script draws the page. You supply accurate content.

## 1. Get the findings

- **A `.json` file was given:** use it, for example the output of `ci/review.py`. Go to step 3.
- **This conversation already has a review of the same scope:** use those findings. Do not review again.
- **Otherwise:** load the `reliability-review` skill before you look at any file, and follow it for the
  given scope, up to and including its step 5. Its rules for working quietly and safely apply here too. Then continue here instead of printing its report.

Do not add, drop or soften findings to make the report look better.

## 2. Write the data file

Write `.reliability/reports/<date>-<scope>.json`, with the date as `YYYY-MM-DD` and a short scope name.
Readers may not know the code, so use full sentences and explain what a customer or an operator
would notice. Never include secrets or personal data.

```json
{
  "project": "shop",
  "scope": "Whole project",
  "verdict": "not_ready",
  "summary": "Two or three sentences: is it safe, what is the biggest risk, what to do first.",
  "findings": [
    {
      "rule": "IDEM-02", "also": ["CALL-04"], "severity": "critical",
      "confirmed": true, "existing": false,
      "title": "A retried payment can charge the customer twice",
      "service": "checkout", "file": "src/payments.js", "line": 9,
      "locations": ["src/orders.js:41"],
      "trigger": "The payment provider takes the money, but its answer is lost.",
      "behavior": "The code sends the same charge again, with nothing that marks it as a repeat.",
      "result": "The customer pays twice, and support finds out from a complaint.",
      "fix": "Create one key for each order and send it with every attempt.",
      "fix_code": "optional: a short code example",
      "proof": "Use a fake provider that records the charge and then times out. Expect one charge.",
      "effort": "small",
      "unknown": "only if confirmed is false: the fact that would settle it"
    }
  ],
  "services": [{"name": "checkout", "called_by": "web", "calls": "payments (no timeout)", "stores": "orders", "copies": "1"}],
  "single_points_of_failure": [{"component": "redis-cart", "copies": "1", "if_lost": "All carts are lost."}],
  "checked": ["Order and payment flow"],
  "not_checked": ["Load balancer timeouts: not in the repository"]
}
```

- `verdict` is `ready`, `ready_with_risks` or `not_ready`. Use `not_ready` if a confirmed critical
  finding is open.
- `effort` is `small` (hours), `medium` (days) or `large` (needs a design or several teams).
- Leave out what does not apply. Leave out `services` for a single service.

## 3. Create the page

Run this from the project folder, with the script's full path. The script is in the folder that holds
this file:

```
python3 <this folder>/scripts/render.py .reliability/reports/<name>.json
```

It writes the `.html` file next to the data and adds the code around each line by itself. If it
reports a mistake in the data, fix the data and run it again. Do not edit the HTML by hand. If
Python 3 is missing, say so and give the normal report as text.

## 4. Hand it over

Give the path of the HTML file, the verdict, and the top one to three findings in a sentence each.
Mention that the report contains code excerpts, so it should be shared like source code. `--no-code`
leaves them out. Do not upload or publish it.
