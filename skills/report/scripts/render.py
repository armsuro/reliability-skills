#!/usr/bin/env python3
"""Draws a self-contained HTML page from the JSON data of a reliability review.

Usage: render.py DATA.json [--output FILE.html] [--root PROJECT] [--no-code]
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
from datetime import date
from html import escape
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
SEVERITIES = ["critical", "high", "medium"]
VERDICTS = {
    "ready": "Ready for production",
    "ready_with_risks": "Ready, with known risks",
    "not_ready": "Not ready for production",
}
AREAS = {
    "CALL": "Calls to other services", "IDEM": "Duplicates", "DATA": "Data and concurrency",
    "JOB": "Queues and jobs", "LOAD": "Load and limits", "ERR": "Error handling",
    "LIFE": "Startup and shutdown", "CHG": "Deploys and contracts", "MIG": "Migrations",
    "INFRA": "Infrastructure", "CODE": "Code and types", "OBS": "Monitoring",
}
EFFORTS = {"small": "hours of work", "medium": "days of work", "large": "needs a design"}
SECRET_FILE = re.compile(r"(^|/)(\.env|.*\.(pem|key|p12|pfx|jks)$|id_[a-z0-9]+$|.*(secret|credential)[^/]*$)", re.I)
SECRET_VALUE = re.compile(
    r"""((?:password|passwd|secret|token|api_?key|private_?key)["']?\s*[:=]\s*["'])[^"']+(["'])""", re.I)


def text(value):
    """Escapes text and turns `code` into <code>."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(str(value)))


def validate(data):
    problems = []
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        return ["the data must be an object with a list called 'findings'"]
    if data.get("verdict") is not None and data["verdict"] not in VERDICTS:
        problems.append(f"verdict must be one of {', '.join(VERDICTS)}")
    for number, item in enumerate(data["findings"], 1):
        missing = [key for key in ("rule", "severity", "title", "file", "fix") if not item.get(key)]
        if missing:
            problems.append(f"finding {number}: missing {', '.join(missing)}")
        if item.get("severity") not in SEVERITIES:
            problems.append(f"finding {number}: severity must be one of {', '.join(SEVERITIES)}")
        if not item.get("scenario") and not (item.get("trigger") and item.get("behavior") and item.get("result")):
            problems.append(f"finding {number}: needs trigger, behavior and result (or scenario)")
        if item.get("effort") and item["effort"] not in EFFORTS:
            problems.append(f"finding {number}: effort must be one of {', '.join(EFFORTS)}")
    for key, fields in (("services", ["name"]), ("single_points_of_failure", ["component", "if_lost"])):
        for number, item in enumerate(data.get(key) or [], 1):
            if not isinstance(item, dict) or any(not item.get(field) for field in fields):
                problems.append(f"{key} {number}: needs {', '.join(fields)}")
    return problems


def rule_names():
    names = {}
    # The review skill is called "review" in the plugin and "reliability-review" where it is installed alone.
    for path in SKILLS.glob("*review/references/rules/*.md"):
        names.update(re.findall(r"^### ([A-Z]+-\d\d) (.+)$", path.read_text(encoding="utf-8"), re.M))
    return names


def excerpt(root, file, line):
    """Returns the lines around the finding, or nothing if the file must not or cannot be shown."""
    try:
        line = int(line)
        path = (root / file).resolve()
        if not path.is_relative_to(root) or SECRET_FILE.search(path.as_posix()) or not path.is_file():
            return ""
        if path.stat().st_size > 2_000_000:
            return ""
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError, TypeError):
        return ""
    if not 1 <= line <= len(lines):
        return ""
    rows = []
    for number in range(max(1, line - 4), min(len(lines), line + 6) + 1):
        code = SECRET_VALUE.sub(r"\1•••\2", lines[number - 1])[:240]
        mark = ' class="hit"' if number == line else ""
        rows.append(f"<span{mark}><b>{number}</b>{escape(code) or ' '}</span>")
    return f'<pre class="code" tabindex="0" aria-label="Code excerpt">{"".join(rows)}</pre>'


def table(headers, rows):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{text(cell)}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def section(anchor, title, body, note=""):
    note = f'<p class="note">{note}</p>' if note else ""
    return f'<section id="{anchor}"><h2>{title}</h2>{note}{body}</section>' if body else ""


def render_finding(number, item, root, names, show_code):
    severity = item["severity"]
    confirmed = item.get("confirmed", False)
    place = f"{item['file']}:{item['line']}" if item.get("line") else str(item["file"])
    rules = [item["rule"], *item.get("also", [])]
    tags = [f'<span class="sev {severity}">{severity.capitalize()}</span>']
    if not confirmed:
        tags.append('<span class="tag">Unconfirmed</span>')
    if item.get("existing"):
        tags.append('<span class="tag">Already there</span>')
    if item.get("service"):
        tags.append(f'<span class="tag">{text(item["service"])}</span>')

    if item.get("trigger") and item.get("behavior") and item.get("result"):
        steps = (("Trigger", "trigger"), ("What the code does", "behavior"), ("Result", "result"))
        what = '<ol class="chain">' + "".join(
            f"<li><h4>{label}</h4><p>{text(item[key])}</p></li>" for label, key in steps) + "</ol>"
    else:
        what = f"<h4>What happens</h4><p>{text(item['scenario'])}</p>"

    parts = [what]
    if show_code:
        parts.append(excerpt(root, item["file"], item.get("line")))
    if not confirmed and item.get("unknown"):
        parts.append(f'<h4>What would settle it</h4><p>{text(item["unknown"])}</p>')
    parts.append(f"<h4>Fix</h4><p>{text(item['fix'])}</p>")
    if item.get("fix_code") and show_code:
        parts.append(f'<pre class="code plain" tabindex="0" aria-label="Example fix">{escape(str(item["fix_code"]))}</pre>')
    if item.get("proof"):
        parts.append(f"<h4>How to prove it</h4><p>{text(item['proof'])}</p>")
    facts = [("Rule", "<br>".join(
        f"{escape(str(rule))}{' · ' + text(names[rule]) if rule in names else ''}" for rule in rules))]
    if item.get("locations"):
        facts.append(("Also at", "<br>".join(f"<code>{escape(str(x))}</code>" for x in item["locations"])))
    if item.get("effort"):
        facts.append(("Effort", EFFORTS[item["effort"]].capitalize()))
    parts.append('<dl class="facts">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts) + "</dl>")

    return (f'<article class="finding {severity}" id="finding-{number}" data-severity="{severity}" '
            f'data-confirmed="{"yes" if confirmed else "no"}">'
            f'<header><p class="tags">{"".join(tags)}</p>'
            f'<h3><a href="#finding-{number}">{number}.</a> {text(item["title"])}</h3>'
            f'<p class="place"><code>{escape(place)}</code></p></header>{"".join(parts)}</article>')


def git(root, *args):
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10)
        return done.stdout.strip() if done.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def render(data, root, show_code=True):
    root = Path(root).resolve()
    names = rule_names()
    findings = sorted(data["findings"], key=lambda f: (
        SEVERITIES.index(f["severity"]), not f.get("confirmed", False), f.get("existing", False)))
    counts = {s: sum(f["severity"] == s for f in findings) for s in SEVERITIES}
    unconfirmed = sum(not f.get("confirmed", False) for f in findings)
    project = data.get("project") or root.name

    verdict = data.get("verdict")
    if not verdict:
        blocking = any(f["severity"] == "critical" and f.get("confirmed") for f in findings)
        verdict = "not_ready" if blocking else "ready_with_risks" if findings else "ready"

    meta = [("Scope", data.get("scope")), ("Date", data.get("date") or date.today().isoformat()),
            ("Commit", git(root, "rev-parse", "--short", "HEAD"))]
    meta = "".join(f"<div><dt>{k}</dt><dd>{text(v)}</dd></div>" for k, v in meta if v)

    total = len(findings)
    bar = "".join(f'<i class="{s}" style="flex:{counts[s]}"></i>' for s in SEVERITIES if counts[s])
    tally = "".join(f'<li class="{s}"><b>{counts[s]}</b> {s}</li>' for s in SEVERITIES)
    overview = (f'<div class="bar" aria-hidden="true">{bar}</div><ul class="tally">{tally}'
                f"<li><b>{unconfirmed}</b> unconfirmed</li></ul>") if total else "<p>No serious problems were found.</p>"

    areas = {}
    for item in findings:
        area = AREAS.get(str(item["rule"]).split("-")[0], "Other")
        areas.setdefault(area, dict.fromkeys(SEVERITIES, 0))[item["severity"]] += 1
    ordered = sorted(areas.items(), key=lambda kv: [-kv[1][s] for s in SEVERITIES])
    area_rows = table(["Area", "Critical", "High", "Medium"],
                      [[name, *(row[s] or "–" for s in SEVERITIES)] for name, row in ordered]) if areas else ""

    def plan_list(items):
        return "<ul>" + "".join(
            f'<li><a href="#finding-{findings.index(f) + 1}">{text(f["title"])}</a>'
            + (f' <span class="effort">{EFFORTS[f["effort"]]}</span>' if f.get("effort") else "") + "</li>"
            for f in items) + "</ul>"
    stages = [
        ("Before the next release", [f for f in findings if f["severity"] == "critical" and f.get("confirmed")]),
        ("Confirm first", [f for f in findings if f["severity"] != "medium" and not f.get("confirmed")]),
        ("Next", [f for f in findings if f["severity"] == "high" and f.get("confirmed")]),
        ("Then", [f for f in findings if f["severity"] == "medium"]),
    ]
    plan = "".join(f"<div><h3>{name}</h3>{plan_list(items)}</div>" for name, items in stages if items)
    plan = f'<div class="plan">{plan}</div>' if plan else ""

    filters = ""
    if total > 1:
        options = [("all", "All"), *((s, s.capitalize()) for s in SEVERITIES if counts[s])]
        if 0 < unconfirmed < total:
            options.append(("confirmed", "Confirmed only"))
        filters = ('<div class="filters" hidden><div role="group" aria-label="Filter findings">' + "".join(
            f'<button type="button" data-filter="{key}" aria-pressed="{"true" if key == "all" else "false"}">{label}</button>'
            for key, label in options)
            + '</div><input type="search" placeholder="Search findings" aria-label="Search findings">'
              '<span class="shown" role="status"></span></div>')
    articles = "".join(render_finding(n, f, root, names, show_code) for n, f in enumerate(findings, 1))

    services = data.get("services") or []
    service_table = table(["Service", "Called by", "Calls", "Stores", "Copies"], [
        [s.get("name", ""), *(s.get(k) or "–" for k in ("called_by", "calls", "stores", "copies"))] for s in services]) if services else ""
    points = data.get("single_points_of_failure") or []
    point_table = table(["Component", "Copies", "If it is lost"], [
        [p["component"], p.get("copies") or "unknown", p["if_lost"]] for p in points]) if points else ""

    def bullets(items):
        return "<ul>" + "".join(f"<li>{text(x)}</li>" for x in items) + "</ul>" if items else ""
    coverage = ""
    if data.get("checked"):
        coverage += f"<h3>Checked</h3>{bullets(data['checked'])}"
    if data.get("not_checked"):
        coverage += f"<h3>Not checked</h3>{bullets(data['not_checked'])}"

    sections = [
        ("plan", "Fix plan", section("plan", "Fix plan", plan)),
        ("areas", "By area", section("areas", "By area", area_rows)),
        ("points", "Single points of failure", section("points", "Single points of failure", point_table)),
        ("services", "Service map", section("services", "Service map", service_table)),
        ("findings", "Findings", section("findings", "Findings", filters + articles if articles else "")),
        ("coverage", "Coverage", section("coverage", "Coverage", coverage)),
    ]
    index = "".join(f'<li><a href="#finding-{n}"><i class="{f["severity"]}"></i>{n}. {text(f["title"])}</a></li>'
                    for n, f in enumerate(findings, 1))
    nav = "".join(f'<li><a href="#{anchor}">{title}</a>'
                  + (f'<ol class="index">{index}</ol>' if anchor == "findings" else "") + "</li>"
                  for anchor, title, body in sections if body)
    guide = section("reading", "How to read this report", (
        "<dl class='facts'>"
        "<dt>Critical</dt><dd>Loses or corrupts data, moves money wrongly, or takes the service down, from an event "
        "that will happen, such as a deploy, a timeout or a retry.</dd>"
        "<dt>High</dt><dd>The same harm from a less common event, or a flow that stays broken until someone steps in.</dd>"
        "<dt>Medium</dt><dd>Degraded service or a slow recovery.</dd>"
        "<dt>Unconfirmed</dt><dd>Depends on something that the code does not show.</dd></dl>"
        "<p>This review was done by an AI assistant that read the code. It did not run the system. Check a finding "
        "before you act on it, and share this file as you would share source code.</p>"))

    digest = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'">
<title>Reliability report: {escape(str(project))}</title>
<style>{STYLE}</style>
</head>
<body>
<nav aria-label="Contents"><ul>{nav}</ul></nav>
<main>
<header class="top">
<p class="kind">Reliability report</p>
<h1>{escape(str(project))}</h1>
<p class="verdict {verdict}">{VERDICTS[verdict]}</p>
{f'<p class="summary">{text(data["summary"])}</p>' if data.get("summary") else ""}
{overview}
<dl class="meta">{meta}</dl>
</header>
{"".join(body for _, _, body in sections)}
{guide}
</main>
<script>{SCRIPT}</script>
</body>
</html>
"""


STYLE = """
:root{color-scheme:light dark;--bg:#fff;--panel:#f3f5f7;--ink:#15202b;--soft:#526070;--line:#d5dbe1;--link:#0b57a4;
--critical:#b4181f;--high:#b84e00;--medium:#806200;--good:#17693a;--hit:#fdebd3;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#10161c;--panel:#1a222b;--ink:#e6ebf0;--soft:#9dabb9;--line:#303b46;
--link:#7db8f5;--critical:#ff8078;--high:#ffa25c;--medium:#e3c04d;--good:#6fcf97;--hit:#45331b}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:4.5rem}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;
display:grid;grid-template-columns:18rem minmax(0,1fr)}
a{color:var(--link)}
a:focus-visible,button:focus-visible,input:focus-visible,pre:focus-visible{outline:2px solid var(--link);outline-offset:2px}
nav{position:sticky;top:0;height:100vh;overflow:auto;padding:2rem 1.25rem;background:var(--panel);
border-right:1px solid var(--line);font-size:.875rem}
nav ul,nav ol{list-style:none;margin:0;padding:0}
nav a{display:block;padding:.3rem 0;color:var(--ink);text-decoration:none}
nav a:hover{text-decoration:underline}
nav>ul>li>a{font-weight:600}
.index a{color:var(--soft);line-height:1.35;padding-left:1rem;position:relative}
.index i{position:absolute;left:0;top:.65rem;width:.5rem;height:.5rem;border-radius:50%}
main{padding:3rem clamp(1.25rem,5vw,4rem) 5rem;max-width:62rem;min-width:0}
h1,h2,h3{line-height:1.2;text-wrap:balance}
h1{font-size:2.5rem;margin:0 0 .75rem;letter-spacing:-.02em;overflow-wrap:anywhere}
h2{font-size:1.5rem;margin:3.5rem 0 1rem}
h3{font-size:1.125rem;margin:1.25rem 0 .5rem}
h4{font-size:.875rem;margin:1.25rem 0 .25rem;color:var(--soft)}
p{margin:0 0 .75rem;max-width:70ch}
code{font:.875em var(--mono);overflow-wrap:anywhere}
.kind{color:var(--soft);margin:0 0 .25rem}
.verdict{font-size:1.25rem;font-weight:650;margin-bottom:.75rem}
.verdict.not_ready{color:var(--critical)}.verdict.ready_with_risks{color:var(--high)}.verdict.ready{color:var(--good)}
.summary{font-size:1.125rem}
.bar{display:flex;gap:3px;height:.75rem;margin:1.5rem 0 .75rem;max-width:44rem}
.bar i{border-radius:2px}
i.critical{background:var(--critical)}i.high{background:var(--high)}i.medium{background:var(--medium)}
.tally{display:flex;flex-wrap:wrap;gap:.25rem 1.75rem;list-style:none;margin:0;padding:0}
.tally b{font-size:1.5rem;font-variant-numeric:tabular-nums}
.tally .critical b{color:var(--critical)}.tally .high b{color:var(--high)}.tally .medium b{color:var(--medium)}
.meta{display:flex;flex-wrap:wrap;gap:.5rem 2rem;margin:1.5rem 0 0;font-size:.875rem}
.meta div{display:flex;gap:.5rem}dt{color:var(--soft)}dd{margin:0}
.plan{display:grid;grid-template-columns:repeat(auto-fit,minmax(11rem,1fr));gap:0 1.75rem}
.plan ul{margin:0;padding-left:1.1rem}.plan li{margin:.4rem 0}
.effort{color:var(--soft);font-size:.875rem;white-space:nowrap}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:.9375rem;font-variant-numeric:tabular-nums}
th,td{text-align:left;vertical-align:top;padding:.6rem 1rem .6rem 0;border-bottom:1px solid var(--line)}
th{color:var(--soft);font-weight:500}td:first-child{font-weight:600}
.filters{position:sticky;top:0;z-index:1;display:flex;flex-wrap:wrap;align-items:center;gap:.75rem;
padding:.75rem 0;background:var(--bg);border-bottom:1px solid var(--line)}
.filters[hidden]{display:none}
.filters div{display:flex;flex-wrap:wrap;gap:.25rem}
button,input{font:inherit;font-size:.875rem;color:var(--ink);background:var(--bg);border:1px solid var(--line);
border-radius:6px;padding:.4rem .7rem;min-height:2.25rem}
button{cursor:pointer}button:hover{background:var(--panel)}
button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.shown{color:var(--soft);font-size:.875rem}
.finding{padding:2rem 0;border-bottom:1px solid var(--line)}
.finding[hidden]{display:none}
.finding h3{font-size:1.3rem;margin:.5rem 0}.finding h3 a{color:var(--soft);text-decoration:none}
.tags{display:flex;flex-wrap:wrap;gap:.5rem;margin:0;font-size:.8125rem}
.sev,.tag{padding:.1rem .55rem;border-radius:4px;border:1px solid var(--line)}
.sev{color:var(--bg);font-weight:600;border-color:transparent}
.sev.critical{background:var(--critical)}.sev.high{background:var(--high)}.sev.medium{background:var(--medium)}
.place{color:var(--soft)}
.chain{list-style:none;margin:1.25rem 0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.75rem}
.chain li{background:var(--panel);border-radius:6px;padding:.9rem 1rem;position:relative}
.chain li+li::before{content:"\\2192";position:absolute;left:-1.45rem;top:.8rem;color:var(--soft)}
.chain h4{margin:0 0 .25rem}.chain p{margin:0;font-size:.9375rem}
.chain li:last-child h4{color:var(--critical)}
.high .chain li:last-child h4{color:var(--high)}.medium .chain li:last-child h4{color:var(--medium)}
.code{margin:1rem 0;padding:.75rem 0;overflow-x:auto;background:var(--panel);border-radius:6px;font:.8125rem/1.6 var(--mono);tab-size:4}
.code.plain{padding:.75rem 1rem}
.code span{display:block;width:max-content;min-width:100%;padding:0 1rem 0 0}
.code b{display:inline-block;width:3.5rem;padding-right:1rem;text-align:right;font-weight:400;color:var(--soft);user-select:none}
.code .hit{background:var(--hit)}
.facts{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:.35rem 1.25rem;margin:1.25rem 0;font-size:.9375rem}
@media (max-width:60rem){body{display:block}nav{position:static;height:auto;border:0;border-bottom:1px solid var(--line);padding:1rem 1.25rem}
.index{display:none}nav>ul{display:flex;flex-wrap:wrap;gap:0 1.25rem}main{padding-top:2rem}h1{font-size:2rem}}
@media (max-width:44rem){.chain{grid-template-columns:1fr;gap:1.5rem}.chain li+li::before{content:"\\2193";left:1rem;top:-1.45rem}
.filters{position:static}input{flex:1}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{:root{--bg:#fff;--panel:#f3f5f7;--ink:#15202b;--soft:#526070;--line:#d5dbe1;--link:#0b57a4;--critical:#b4181f;
--high:#b84e00;--medium:#806200;--good:#17693a;--hit:#fdebd3}
body{display:block;font-size:11pt;print-color-adjust:exact;-webkit-print-color-adjust:exact}nav,.filters{display:none}main{padding:0;max-width:none}
.finding[hidden]{display:block}.chain li,.code,tr{break-inside:avoid}h2,h3,h4{break-after:avoid}.code span{width:auto;white-space:pre-wrap}}
"""

SCRIPT = """
(function () {
  var box = document.querySelector('.filters');
  if (!box) return;
  var items = Array.from(document.querySelectorAll('.finding'));
  var buttons = Array.from(box.querySelectorAll('button'));
  var search = box.querySelector('input');
  var shown = box.querySelector('.shown');
  var filter = 'all';
  function apply() {
    var words = search.value.trim().toLowerCase();
    var count = 0;
    items.forEach(function (item) {
      var match = (filter === 'all' || item.dataset.severity === filter ||
        (filter === 'confirmed' && item.dataset.confirmed === 'yes')) &&
        item.textContent.toLowerCase().includes(words);
      item.hidden = !match;
      if (match) count += 1;
    });
    buttons.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.filter === filter)); });
    shown.textContent = count === items.length ? '' : count + ' of ' + items.length + ' shown';
  }
  buttons.forEach(function (b) { b.addEventListener('click', function () { filter = b.dataset.filter; apply(); }); });
  search.addEventListener('input', apply);
  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[href^="#finding-"]');
    if (link && document.querySelector(link.getAttribute('href')).hidden) { filter = 'all'; search.value = ''; apply(); }
  });
  box.hidden = false;
})();
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("data", type=Path)
    parser.add_argument("--output", type=Path, help="default: next to the data file")
    parser.add_argument("--root", type=Path, default=Path("."), help="project folder, for code excerpts")
    parser.add_argument("--no-code", action="store_true", help="leave out code excerpts")
    args = parser.parse_args()
    try:
        data = json.loads(args.data.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        sys.exit(f"Cannot read {args.data}: {error}")
    problems = validate(data)
    if problems:
        sys.exit("Fix the data file:\n- " + "\n- ".join(problems))
    output = args.output or args.data.with_suffix(".html")
    output.write_text(render(data, args.root, not args.no_code), encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
