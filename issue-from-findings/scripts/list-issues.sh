#!/usr/bin/env bash
# List open (non-archived) issues for dedup scanning.
# Usage: list-issues.sh [issues-dir]   (default: docs/issues)
# Prints one line per issue: severity  priority  id  title
set -euo pipefail

DIR="${1:-docs/issues}"
[ -d "$DIR" ] || { echo "(no issues dir: $DIR)"; exit 0; }

found=0
while IFS= read -r f; do
  [ -f "$f" ] || continue
  status=$(grep -m1 '^status:' "$f" | sed 's/status:[[:space:]]*//' | tr -d '[:space:]"' || true)
  [ "$status" = "done" ] && continue
  sev=$(grep -m1 '^severity:' "$f" | sed 's/severity:[[:space:]]*//' | tr -d '[:space:]"' || echo "?")
  pri=$(grep -m1 '^priority:' "$f" | sed 's/priority:[[:space:]]*//' | tr -d '[:space:]"' || echo "?")
  title=$(grep -m1 '^# ' "$f" | sed 's/^# //' || echo "(no title)")
  printf '%-8s %-6s %s\n' "$sev" "$pri" "$(basename "$f") :: $title"
  found=1
done < <(find "$DIR" -maxdepth 1 -name '????-??-??-*.md' | sort)

[ "$found" -eq 1 ] || echo "(no open issues in $DIR)"
