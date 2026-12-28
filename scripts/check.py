#!/usr/bin/env python3
"""Checks the rules and skills, and builds the Codex agents from agents/*.md.

Usage: scripts/check.py          write codex/agents/*.toml, then check everything
       scripts/check.py --ci     only check, and fail if the Codex agents are out of date
"""
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / "skills" / "review"
FIELDS = ["Severity", "Find", "Breaks", "Skip when", "Fix", "Prove"]
SEVERITIES = {"critical", "high", "medium"}
errors = []


def split_frontmatter(path):
    match = re.match(r"---\n(.*?)\n---\n+(.*)", path.read_text(), re.S)
    if not match:
        errors.append(f"{path.relative_to(ROOT)}: no frontmatter")
        return {}, ""
    pairs = (line.split(":", 1) for line in match[1].splitlines() if ":" in line)
    return {key.strip(): value.strip() for key, value in pairs}, match[2]


def check_rules():
    ids = set()
    index = (REVIEW / "SKILL.md").read_text()
    for path in sorted((REVIEW / "references" / "rules").glob("*.md")):
        if f"references/rules/{path.name}" not in index:
            errors.append(f"{path.name}: not in the table in review/SKILL.md")
        for block in re.split(r"^### ", path.read_text(), flags=re.M)[1:]:
            heading = block.splitlines()[0]
            match = re.match(r"([A-Z]+-\d\d) \S", heading)
            if not match:
                errors.append(f"{path.name}: bad heading '{heading}'")
                continue
            if match[1] in ids:
                errors.append(f"{path.name}: {match[1]} is used twice")
            ids.add(match[1])
            if re.findall(r"^- \*\*(.+?):\*\*", block, re.M) != FIELDS:
                errors.append(f"{path.name}: {match[1]} needs exactly these fields: {', '.join(FIELDS)}")
            severity = re.search(r"\*\*Severity:\*\* (\w+)", block)
            if not severity or severity[1] not in SEVERITIES:
                errors.append(f"{path.name}: {match[1]} has an unknown severity")
    return ids


def check_references(ids):
    prefixes = {i.split("-")[0] for i in ids}
    files = [p for d in ("skills", "agents", "evals/cases") for p in (ROOT / d).rglob("*")
             if p.suffix in {".md", ".json"}]
    for path in files + [ROOT / "README.md", ROOT / "directory" / "README.md"]:
        text = path.read_text()
        name = path.relative_to(ROOT)
        for prefix, number in re.findall(r"\b([A-Z]+)-(\d\d)\b", text):
            if prefix in prefixes and f"{prefix}-{number}" not in ids:
                errors.append(f"{name}: unknown rule {prefix}-{number}")
        if path.suffix == ".md":
            for target in re.findall(r"\]\((?!https?:|#)([^)#]+)", text):
                if not (path.parent / target).exists():
                    errors.append(f"{name}: broken link {target}")
    index = (REVIEW / "SKILL.md").read_text()
    for folder in ("languages", "cloud"):
        for path in (REVIEW / "references" / folder).glob("*.md"):
            if f"references/{folder}/{path.name}" not in index:
                errors.append(f"{path.name}: not listed in review/SKILL.md")


def check_skills():
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        meta, _ = split_frontmatter(path)
        if meta.get("name") != path.parent.name:
            errors.append(f"{path.parent.name}: the name must match its folder")
        if not 0 < len(meta.get("description", "")) <= 1024:
            errors.append(f"{path.parent.name}: the description must be 1 to 1024 characters")


def build_codex_agents(ci):
    for path in sorted((ROOT / "agents").glob("*.md")):
        meta, body = split_frontmatter(path)
        if "'''" in body:
            errors.append(f"{path.name}: must not contain '''")
            continue
        # Codex has no plugin prefix, so the names carry it.
        body, description = (re.sub(r"\breliability:(?=[a-z])", "reliability-", text) for text in (body, meta["description"]))
        toml = (f"# Generated from agents/{path.name} by scripts/check.py. Do not edit.\n"
                f"name = {json.dumps('reliability-' + meta['name'])}\n"
                f"description = {json.dumps(description)}\n"
                f"developer_instructions = '''\n{body.strip()}\n'''\n")
        tomllib.loads(toml)
        target = ROOT / "codex" / "agents" / f"reliability-{path.stem}.toml"
        if ci:
            if not target.exists() or target.read_text() != toml:
                errors.append(f"{target.name}: out of date, run scripts/check.py")
        else:
            target.write_text(toml)


ids = check_rules()
check_references(ids)
check_skills()
if f"{len(ids)} rules" not in (ROOT / "README.md").read_text():
    errors.append(f"README.md: the number of rules should be {len(ids)}")
build_codex_agents("--ci" in sys.argv)
if errors:
    sys.exit("\n".join(errors))
print(f"OK: {len(ids)} rules")
