#!/usr/bin/env python3
"""Reviews the changes on this branch in CI, and fails on serious new problems.

Usage: ci/review.py --base origin/main [--fail-on critical|high|medium|never]

Run it from the repository to review. It needs git history back to the base, the `claude` CLI
and its login or API key. It only reads the code.

Exit codes: 0 passed, 1 blocking findings, 2 the review itself did not work.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "reliability-report" / "scripts"))

import render  # noqa: E402

LEVELS = ["critical", "high", "medium"]


def run_review(scope, cwd=".", model=None, budget=5.0, timeout=1800, settings="user"):
    """Runs the review skill and returns its JSON report, with the cost and any refused actions."""
    command = [
        "claude", "-p", f"/reliability:reliability-review {scope} --json",
        "--plugin-dir", str(ROOT),
        # The code under review must not bring its own hooks, permissions or MCP servers.
        "--setting-sources", settings, "--strict-mcp-config",
        "--permission-mode", "default",
        "--disallowedTools", "Edit", "Write", "NotebookEdit", "WebFetch", "WebSearch",
        "--max-budget-usd", str(budget),
        "--output-format", "json",
    ]
    if model:
        command += ["--model", model]
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=timeout)
    try:
        output = json.loads(done.stdout)
        text = output["result"]
        report = json.loads(text[text.index("{"):text.rindex("}") + 1])
        for finding in report["findings"]:
            if finding["severity"] not in LEVELS:
                raise ValueError(f"unknown severity {finding['severity']}")
    except (ValueError, KeyError) as error:
        raise RuntimeError(f"no usable report ({error}): {(done.stdout or done.stderr)[-1500:]}") from error
    report["cost_usd"] = output.get("total_cost_usd") or 0
    report["denied"] = [d["tool_name"] + " " + json.dumps(d["tool_input"])
                        for d in output.get("permission_denials", [])]
    return report


def is_blocking(finding, fail_on):
    return (
        fail_on != "never"
        and finding.get("confirmed", False)
        and not finding.get("existing", False)
        and LEVELS.index(finding["severity"]) <= LEVELS.index(fail_on)
    )


def to_markdown(report, fail_on):
    lines = ["## Reliability review", ""]
    if not report["findings"]:
        lines.append("No serious problems found.")
    for finding in report["findings"]:
        notes = [text for text, on in (
            ("blocks the merge", is_blocking(finding, fail_on)),
            ("already there", finding.get("existing")),
            ("unconfirmed", not finding.get("confirmed"))) if on]
        lines += [
            f"### [{finding['severity'].capitalize()}] {finding['title']} ({finding['rule']})",
            f"`{finding['file']}:{finding['line']}`" + (f" · {', '.join(notes)}" if notes else ""), "",
            f"**What happens:** {finding['scenario']}", "",
            f"**Fix:** {finding['fix']}", "",
        ]
    if report.get("not_checked"):
        lines += ["### Not checked", ""] + [f"- {item}" for item in report["not_checked"]]
    return "\n".join(lines) + "\n"


def annotation(finding, blocking):
    def clean(text):
        return str(text).replace("%", "%25").replace("\r", "").replace("\n", " ")
    level = "error" if blocking else "warning"
    path = clean(finding["file"]).replace(",", "%2C").replace(":", "%3A")
    return f"::{level} file={path},line={int(finding['line'])}::{clean(finding['title'])}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", required=True, help="branch or commit to compare with")
    parser.add_argument("--fail-on", choices=LEVELS + ["never"], default="critical")
    parser.add_argument("--model")
    parser.add_argument("--budget", type=float, default=5.0, help="most to spend, in US dollars")
    parser.add_argument("--output", default="reliability-report.json")
    parser.add_argument("--html", help="also write an HTML report to this file")
    args = parser.parse_args()

    changed = subprocess.run(["git", "diff", "--quiet", f"{args.base}...HEAD", "--"],
                             capture_output=True, text=True)
    if changed.returncode == 0:
        print("No changes to review.")
        return 0
    if changed.returncode != 1:
        print(f"Cannot compare with {args.base}: {changed.stderr.strip()}", file=sys.stderr)
        return 2

    try:
        report = run_review(args.base, model=args.model, budget=args.budget)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(f"The review did not finish: {error}", file=sys.stderr)
        return 2

    Path(args.output).write_text(json.dumps(report, indent=2))
    if args.html:
        problems = render.validate(report)
        if problems:
            print("No HTML report: " + "; ".join(problems), file=sys.stderr)
        else:
            page = render.render({"scope": f"Changes since {args.base}", **report}, ".")
            Path(args.html).write_text(page, encoding="utf-8")
    markdown = to_markdown(report, args.fail_on)
    print(markdown)
    blocking = [f for f in report["findings"] if is_blocking(f, args.fail_on)]
    if os.environ.get("GITHUB_ACTIONS"):
        for finding in report["findings"]:
            print(annotation(finding, finding in blocking))
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            summary.write(markdown)
    for action in report["denied"]:
        print(f"Refused: {action[:300]}", file=sys.stderr)
    print(f"{len(report['findings'])} findings, {len(blocking)} blocking, ${report['cost_usd']:.2f}")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
