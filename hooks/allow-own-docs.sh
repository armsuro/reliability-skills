#!/bin/sh
# Approves reading this plugin's own Markdown files under skills/, and nothing else.
# For any other file it prints nothing, so Claude Code's usual permission rules apply.
root=$(cd "$(dirname "$0")/.." && pwd) || exit 0
real=$(cd "$root" && pwd -P) || exit 0

# Quotes inside JSON strings are escaped, so this only matches a real "file_path" key.
paths=$(grep -o '"file_path" *: *"[^"]*"' | sed 's/^"file_path" *: *"//; s/"$//')

case $paths in
  *..* | *\\* | *'
'*) exit 0 ;;
esac
case $paths in
  "$root"/skills/*.md | "$real"/skills/*.md)
    echo '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"allow","permissionDecisionReason":"reliability plugin reference file"}}' ;;
esac
exit 0
