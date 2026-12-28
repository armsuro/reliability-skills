#!/usr/bin/env python3
"""Runs the review on example services with known bugs and scores the result.

It uses default permissions, so an action that would show a permission prompt fails the case.

Usage: evals/run.py [case ...] [--model MODEL]

Needs the `claude` CLI, logged in. Each case is one paid Claude Code session.
"""
import argparse
import json
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases"
RESULTS = ROOT / "evals" / "results"
sys.path.insert(0, str(ROOT / "ci"))

from review import run_review  # noqa: E402


def matches(finding, want):
    return (
        ("file" not in want or finding["file"].endswith(want["file"]))
        and ("rules" not in want or bool({finding["rule"], *finding.get("also", [])} & set(want["rules"])))
        and ("severity" not in want or finding["severity"] in want["severity"])
    )


def review(case, model):
    with tempfile.TemporaryDirectory() as tmp:
        # The copy leaves out expected.json, so the review cannot see the answers.
        project = Path(tmp) / case
        shutil.copytree(CASES / case, project, ignore=shutil.ignore_patterns("expected.json"))
        # "project" leaves out your own settings, which could hide a permission prompt.
        return run_review("all", cwd=project, model=model, settings="project")


def score(case, model):
    expected = json.loads((CASES / case / "expected.json").read_text())
    try:
        report = review(case, model)
    except Exception as error:
        return False, f"{case}: ERROR {error}"
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{case}.json").write_text(json.dumps(report, indent=2))

    findings = report["findings"]
    missed = [w["name"] for w in expected["expect"] if not any(matches(f, w) for f in findings)]
    # An unconfirmed finding is a question to the reader, so it does not count as a false alarm.
    confirmed = [f for f in findings if f["confirmed"]]
    wrong = [w["name"] for w in expected["forbid"] if any(matches(f, w) for f in confirmed)]
    known = expected["expect"] + expected["forbid"]
    extra = [f for f in findings if not f["confirmed"] or not any(matches(f, w) for w in known)]

    total = len(expected["expect"])
    lines = [f"{case}: found {total - len(missed)}/{total}, false alarms {len(wrong)}, "
             f"other findings {len(extra)}, refused actions {len(report['denied'])}, ${report['cost_usd']:.2f}"]
    lines += [f"  missed: {name}" for name in missed]
    lines += [f"  false alarm: {name}" for name in wrong]
    lines += [f"  refused (a user would see a prompt): {action[:200]}" for action in report["denied"]]
    lines += [f"  other: [{f['severity']}{'' if f['confirmed'] else ', unconfirmed'}] {f['rule']} {f['file']}:{f['line']} {f['title']}" for f in extra]
    return not missed and not wrong and not report["denied"], "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cases", nargs="*")
    parser.add_argument("--model")
    args = parser.parse_args()
    cases = args.cases or sorted(p.name for p in CASES.iterdir() if p.is_dir())
    with ThreadPoolExecutor(max_workers=8) as pool:
        passed = True
        for job in as_completed([pool.submit(score, case, args.model) for case in cases]):
            ok, text = job.result()
            print(text, flush=True)
            passed = passed and ok
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
