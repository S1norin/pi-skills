#!/usr/bin/env bash
# Scaffold a new issue file from the fixed template.
# Usage: new-issue.sh [issues-dir] <short-slug>
#   issues-dir defaults to docs/issues in the current working directory.
# Refuses to overwrite an existing file.
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: new-issue.sh [issues-dir] <short-slug>" >&2
  exit 2
fi

# Allow optional dir argument
if [ "$#" -ge 2 ]; then
  DIR="$1"; SLUG="$2"
else
  DIR="docs/issues"; SLUG="$1"
fi

# Normalize slug: lowercase, [a-z0-9-] only, max 60 chars
SLUG="$(echo "$SLUG" | tr 'A-Z' 'a-z' | tr -cs 'a-z0-9-' '-' | sed -e 's/^-*//' -e 's/-*$//' | cut -c1-60)"
if [ -z "$SLUG" ]; then
  echo "Error: empty slug after normalization" >&2
  exit 2
fi

DATE="$(date +%F)"
mkdir -p "$DIR"
FILE="$DIR/${DATE}-${SLUG}.md"

if [ -e "$FILE" ]; then
  echo "Error: $FILE already exists — dedup check says update it, don't recreate." >&2
  exit 3
fi

cat > "$FILE" <<EOF
---
id: ${DATE}-${SLUG}
status: open
severity: High
priority: P1
area:
source:
---

# <Short imperative title>

## Summary
<What's wrong / what to build, and why it matters.>

## Evidence
<Verbatim quote, <= 30 lines>

## Root cause
unknown — needs diagnosis

## Acceptance (done when)
- <Observable outcome>

## Notes
EOF

echo "Created: $FILE"
