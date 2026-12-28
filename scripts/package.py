#!/usr/bin/env python3
"""Builds the edition for Anthropic's plugin directory in dist/directory.

It is the same plugin without the hook, because the directory refuses hooks from publishers that
are not verified. Its branch is called "directory". See "Release" in README.md.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "directory"
NO_CACHE = shutil.ignore_patterns("__pycache__")

if OUT.exists():
    shutil.rmtree(OUT)
(OUT / ".claude-plugin").mkdir(parents=True)
for name in ("plugin.json", "icon.png"):
    shutil.copy2(ROOT / ".claude-plugin" / name, OUT / ".claude-plugin" / name)
for name in ("skills", "agents"):
    shutil.copytree(ROOT / name, OUT / name, ignore=NO_CACHE)
shutil.copy2(ROOT / "LICENSE", OUT / "LICENSE")
shutil.copy2(ROOT / "directory" / "README.md", OUT / "README.md")

if (OUT / "hooks").exists() or "hooks" in (OUT / ".claude-plugin" / "plugin.json").read_text():
    sys.exit("The directory edition must not contain hooks")
print(f"Built {OUT.relative_to(ROOT)}")
