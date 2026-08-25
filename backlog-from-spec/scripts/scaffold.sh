#!/usr/bin/env bash
# Scaffold the fixed backlog skeleton for backlog-from-spec.
# Usage: scaffold.sh [out-path] <title>
#   out-path defaults to docs/tasks.md in the current working directory.
# Refuses to overwrite an existing file.
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: scaffold.sh [out-path] <title>" >&2
  exit 2
fi

if [ "$#" -ge 2 ]; then
  OUT="$1"; TITLE="$2"
else
  OUT="docs/tasks.md"; TITLE="$1"
fi

if [ -e "$OUT" ]; then
  echo "Error: $OUT already exists — propose a new name (e.g. docs/tasks-<slug>.md), never overwrite." >&2
  exit 3
fi

mkdir -p "$(dirname "$OUT")"
DATE="$(date +%F)"

cat > "$OUT" <<EOF
# Backlog: ${TITLE}

> **Generated from**: <source path(s)> (as of ${DATE})
> **Model**: spec-kit phases + BMAD story rules + superpowers right-sizing

## Goal
<One sentence: what this builds.>

## Global Constraints
<Verbatim from the source: version floors, dependency limits, naming rules,
platform/deadline — one line each. Every task implicitly includes these.>

## Requirements Coverage

| Req | Source | Task(s) |
|---|---|---|
| R1 <name> | <file> §<section> | <Txxx> |

<!-- Every requirement must map to >= 1 task or be marked "out of scope: <reason>" -->

## Phase 1: Setup

**Purpose**: shared infrastructure
- [ ] T001 <description with exact file paths>

## Phase 2: Foundational (gates all items)

**Purpose**: blocking prerequisites — no item work starts until this phase is done
- [ ] T002 <description with exact file paths>

**Checkpoint**: foundation ready — item work can begin.

## Phase 3: <Item 1 — P1> 🎯 MVP

**Goal**: <one line>
**Acceptance**:
- <observable, verifiable outcome>
**Independent test**: <how to verify this item works standalone>

- [ ] T003 [P] [I1] <description with exact file paths>
- [ ] T004 [I1] <description with exact file paths> (depends on T003)

**Checkpoint**: Item 1 fully functional and testable independently.

## Phase N: Polish & Cross-Cutting

- [ ] T0XX [P] <docs / refactor / perf / security hardening, exact paths>

## Dependencies & Execution Order

- **Phase 1**: no dependencies
- **Phase 2**: depends on Phase 1 — BLOCKS all items
- **Phase 3+**: depend on Phase 2; items may proceed in parallel or in priority order
- **Final**: depends on all desired items
- **Within items**: models before services, services before endpoints; tests written first (failing) before implementation
- **Parallel**: all [P] tasks in the same phase can run concurrently
EOF

echo "Created: $OUT"
