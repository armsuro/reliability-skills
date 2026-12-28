#!/bin/sh
# Installs the skills, and the Codex agents, for tools that read .agents/skills.
#
#   scripts/install.sh                 for you, in every project
#   scripts/install.sh --project DIR   for one project
#   scripts/install.sh --uninstall [--project DIR]
#
# Claude Code users should install the plugin instead: see README.md.
set -eu

root=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME
uninstall=false

while [ $# -gt 0 ]; do
  case $1 in
    --project)
      [ $# -ge 2 ] || { echo "--project needs a folder" >&2; exit 2; }
      base=$(cd "$2" && pwd); shift 2 ;;
    --uninstall) uninstall=true; shift ;;
    *) sed -n '2,8p' "$0" >&2; exit 2 ;;
  esac
done

# These tools have no plugin prefix, so "review" is installed as "reliability-review".
# Only the folders and files that belong to this package are replaced or removed.
for skill in "$root"/skills/*/; do
  name=$(basename "$skill")
  target=$base/.agents/skills/reliability-$name
  rm -rf "$target"
  if ! $uninstall; then
    mkdir -p "$base/.agents/skills"
    cp -R "$root/skills/$name" "$target"
    find "$target" -name '*.md' | while IFS= read -r file; do
      sed -e "s/^name: $name\$/name: reliability-$name/" \
          -e 's/reliability:\([a-z]\)/reliability-\1/g' \
          -e 's|\.\./review/|../reliability-review/|g' "$file" > "$file.tmp"
      mv "$file.tmp" "$file"
    done
    echo "installed $target"
  else
    echo "removed $target"
  fi
done

for agent in "$root"/codex/agents/*.toml; do
  target=$base/.codex/agents/$(basename "$agent")
  if ! $uninstall; then
    mkdir -p "$base/.codex/agents"
    cp "$agent" "$target"
    echo "installed $target"
  else
    rm -f "$target"
    echo "removed $target"
  fi
done
