---
name: backlog-from-spec
description: Use when an approved source artifact (spec, PRD, research doc, plan) must be decomposed into a phased, dependency-ordered backlog file with acceptance criteria — spec-kit phase structure (Setup → Foundational → independent items → Polish), BMAD story rules (single-session size, no forward deps, AC coverage map), superpowers right-sizing (exact file paths, interfaces, checkpoints). Use after the spec exists; not for turning a vague idea into work, and not for per-finding issue files (that is issue-from-findings).
---

# Backlog From Spec

Decompose one source artifact into a single phased, dependency-ordered
backlog file. One file per project/feature — the complement of
`issue-from-findings` (which makes one file *per finding*).

## Input (exactly one source, required)

- A spec / PRD / plan / research doc — a file path or a URL
- If the user gives a vague idea instead, **stop**: a backlog generated from
  vibes is a to-do dump. Ask for (or help write) the spec first, then rerun.

## Output

Single markdown file, default `docs/tasks.md` (override with an argument).
**Never overwrite an existing file** — propose `docs/tasks-<slug>.md` or
`docs/tasks-<slug>-YYYY-MM-DD.md` instead.

Scaffold the fixed skeleton first, then fill it:

```bash
bash $HOME/.pi/agent/skills/pi-skills/backlog-from-spec/scripts/scaffold.sh [out-path] <title>
```

## Workflow

### 1. Read the source fully

Read the complete source (no skimming — a requirements coverage map built on
partial reading silently drops work). Note the spec's global constraints
(version floors, dependency limits, naming rules, platform/deadline) for the
header: copy them **verbatim**, one line each.

### 2. Scope check

- If the source covers **multiple independent subsystems**, stop and propose
  splitting into separate backlogs — one per subsystem, each independently
  deliverable. Confirm before generating.
- Define the **MVP boundary**: which requirements are P1 (first increment)?
  If the spec doesn't say, propose one and get confirmation.

### 3. Extract requirements → coverage map

Number the requirements (R1, R2, …) with a source citation each
(`<file> §<section>`). This list drives everything: **every requirement must
map to ≥ 1 task, or be explicitly marked "out of scope" with a reason.**
Silent drops are the #1 backlog failure mode.

### 4. Generate phases and tasks

Fixed phase structure (spec-kit):

1. **Phase 1 — Setup**: shared infrastructure (project structure, config, tooling)
2. **Phase 2 — Foundational**: blocking prerequisites; **gates all items**
3. **Phase 3+ — one phase per item** (story/feature cluster), in priority order P1 → P2 → P3
4. **Final — Polish & Cross-Cutting**: docs, refactor, perf, security hardening

Per-item phase, in this order:

```
**Goal**: <one line — what this delivers>
**Acceptance**:
- <observable, verifiable outcome — not aspirational>
**Independent test**: <how to verify this item works standalone>
- [ ] Txxx [P]? [I<n>] <description with exact file paths> (depends on Tyyy)?
**Checkpoint**: <state where this item is fully functional and testable>
```

Task rules:

- **Format**: `[ID] [P?] [Item] Description` — sequential IDs (T001, T002, …),
  `[P]` = parallel-safe (touches different files, depends only on other `[P]`
  or earlier phases), `[I<n>]` = item tag. **Exact file paths** in every
  description (create vs modify both).
- **Single-session size** (BMAD): one task = completable by one agent in one
  session, and is the smallest unit worth a fresh reviewer's gate. Fold
  setup/config/docs steps into the task whose deliverable needs them; split
  only where a reviewer could meaningfully reject one task while approving its
  neighbor.
- **No forward dependencies within an item**: a task may depend only on
  earlier tasks in the same item or on earlier phases (BMAD critical rule).
- **Ordering inside an item**: models → services → endpoints; tests written
  first and failing, then implementation (when the item has tests).
- **Interfaces**: when a task consumes/produces a component another task
  relies on, add `(consumes: <exact signature/name from Tyyy>)` — task
  implementers see only their own task.

### 5. Self-check before writing

- [ ] Coverage map complete: every R has ≥ 1 task or an explicit out-of-scope row
- [ ] Every item has Goal + Acceptance + Independent test + Checkpoint
- [ ] No forward dependencies within an item; Foundational gates everything
- [ ] Every task: exact paths, single-session size, sequential IDs
- [ ] Task count sane: **aim 8–25**. If the source yields > 25, stop and
      split (scope check) rather than emit a novel.

### 6. Write the file, then report

Report: task count, phase list, MVP boundary, parallel opportunities, and any
coverage gaps (requirements left without tasks, with the reason).

## Template

The scaffold script writes the exact skeleton; do not invent sections. The
finished file must keep, in order: header (Goal / Generated from / Global
Constraints) → Requirements Coverage table → phases → Dependencies & Execution
Order.

## Handoff to execution

The generated file is the **plan**. If the repo has its own execution tracker
(e.g. a TODO file with a session protocol), promote the current phase's active
tasks there per that repo's conventions — keep the backlog file as the source
of truth for order, deps, and acceptance; check tasks off in both.

## When NOT to use

- Turning raw findings/failed runs into per-finding issue files → `issue-from-findings`
- The spec doesn't exist yet → write the spec first
- A one-off task that needs no decomposition → just do it
