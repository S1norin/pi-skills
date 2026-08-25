---
name: issue-from-findings
description: Use when findings need to become trackable backlog items — a failed run/job, sweep or eval report, research doc, error log, or pasted notes should be turned into structured, deduplicated, bounded issue files (one markdown file per finding, front-matter + acceptance criteria). Never use for filing issues directly to GitHub.
---

# Issue From Findings

Convert findings from a concrete source into one structured issue file per
finding. Local markdown only — filing to GitHub is a separate, explicit step.

## Inputs (exactly one)

- A file path (sweep report, eval log, research doc, CI log)
- Pasted text / error log in the conversation
- A GitHub Actions run/job URL (triage first: `gh run view <id> --json jobs`,
  then fetch failing job logs, keep only error-bearing lines)

If no source is given, ask. **Never generate issues from "the repo state in
general"** — a vague source produces a vague backlog.

## Output location

`docs/issues/` in the current repo root by default (override with an
`--issues-dir` argument in the request). One file per finding:
`YYYY-MM-DD-<short-slug>.md`.

## Workflow

1. **Read the source fully** (for files) or parse the URL (for CI runs).
2. **Extract findings.** One finding = one failure class or one independently
   deliverable piece of work. If a single file contains 20 distinct problems,
   that is 20 candidate findings — triage them (step 5).
3. **Dedup first.** List existing open issues:
   ```bash
   bash $HOME/.pi/agent/skills/pi-skills/issue-from-findings/scripts/list-issues.sh [issues-dir]
   ```
   If a finding matches an open issue (same failure class, same file/test,
   same root cause), **do not create a new file** — append the new Evidence to
   the existing file instead and report it as "updated".
4. **Scaffold each file:**
   ```bash
   bash $HOME/.pi/agent/skills/pi-skills/issue-from-findings/scripts/new-issue.sh [issues-dir] <short-slug>
   ```
   then fill in the body. The template is fixed (see below) — do not invent new
   sections.
5. **Triage beyond the cap.** Default cap: **10 issues per run** (user can
   override). Rank the rest by severity × deadline pressure; file the top N and
   report the remainder as "considered, not filed" with a one-line reason each.
6. **Report:** created / updated / skipped (with the existing file it matched)
   / not-filed lists.

## Template (fixed)

```markdown
---
id: YYYY-MM-DD-<slug>
status: open            # open | in-progress | done
severity: High          # Critical | High | Medium | Low
priority: P1            # P0 | P1 | P2
area: <component>
source: <path or URL of the evidence>
---

# <Short imperative title, ≤ 10 words>

## Summary
<1–2 lines: what's wrong / what to build, and why it matters.>

## Evidence
<Verbatim quote of the real log line / report row / file reference.
≤ 30 lines. Quote, don't paraphrase — no paraphrased "errors" in this section.>

## Root cause
<Only if already verified. Otherwise: "unknown — needs diagnosis".
NEVER guess a root cause here.>

## Acceptance (done when)
- <Observable, verifiable outcome>
- <Second check where useful — e.g. "regenerated report shows X">

## Notes
<Dependencies on other issues (link by id), suggested approach in ≤ 3 lines.
Optional — omit if empty.>
```

## Hard rules

- **Extract, don't invent.** Evidence is verbatim from the source. If the
  source doesn't contain the fact, the issue doesn't get it.
- **One failure class per file.** Big work gets split, or file the smallest
  independently-valuable chunk and note the rest in Notes.
- **Single-session size.** Each issue must be completable by one agent in one
  session. If it isn't, it's an epic, not an issue — file the first step.
- **Severity:** Critical = blocks a deadline/release or data loss ·
  High = major function broken, no workaround · Medium = impaired, workaround
  exists · Low = cosmetic/convenience.
- **Priority:** P0 = deadline anchor exists (state the deadline in Summary) ·
  P1 = next natural work item · P2 = backlog.
- **Local only.** Never call `gh issue create` or touch a remote from this
  skill. To file later, humans/agents run it explicitly, e.g.:
  `gh issue create --title "$(grep '^# ' FILE | cut -c3-)" --body-file FILE`
  (front matter must be stripped first).
- **Lifecycle:** when an issue is done, set `status: done` and move the file
  to `<issues-dir>/archive/` (keep `YYYY-MM-DD-` prefix). The open list stays
  small by construction.

## When NOT to use

- The user just wants a summary/answer, not trackable items
- Filing/creating issues on GitHub or another tracker directly
- Triage of a live incident (that's debugging, not backlog work)
