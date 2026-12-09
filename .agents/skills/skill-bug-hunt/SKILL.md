---
name: skill-bug-hunt
description: Find and confirm user-facing bugs in the running application and write a daily Markdown report.
disable-model-invocation: true
---

Find user-noticeable bugs in the running application and write a Markdown report.

Act as the **Coordinator**. Delegate exploration to **Hunter** subagents and confirmation to **Verifier** subagents. Keep your own context small.

## Scope

- **In scope:** User-noticeable defects that a human can reproduce in the running application.
- **Out of scope:** Root causes, code diagnoses, fix suggestions, code edits, and theoretical or code-only issues.
- **Evidence rule:** Every reported bug must be confirmed in the live application by an independent Verifier.

## Workflow

### 1. Check the Running Application

1. Check if the application is already running (see `docs/developer/quick-start.md` for ports and commands).
2. If it is not running, start it and wait until the frontend and backend respond. Record whether you started it.
3. Record the base URL, run mode (Docker or local), current Git branch, and short commit hash.
4. Confirm `playwright-cli` works (see `.agents/skills/playwright-cli/SKILL.md`). If the app cannot start or respond, stop and report the blocker.

### 2. Read History

Check `bug-reports/` for up to the 7 most recent reports.

- Collect previously reported open bugs so you do not re-report duplicates.
- Read each report's **Coverage Log** to see which surfaces and lenses were covered most recently.
- Note the last audited commit hash. Run `git log <last-commit>..HEAD --stat` to list recently changed files.

If `bug-reports/` does not exist, treat all surfaces as uncovered.

### 3. Map Application Surfaces

Discover the current user-facing surfaces from the codebase and live navigation. Do not assume fixed features.

Check:

- Frontend entry points, routes, pages, and features (`frontend/src/app/`, `frontend/src/pages/`, `frontend/src/features/`).
- Backend delivery endpoints (`backend/src/*/presentation/`).
- Live navigation links, menus, forms, and interactive views.

List each distinct **Surface** (for example: route, screen, modal flow, or user workflow).

### 4. Build Hunt Charters

Assign 3 to 5 non-overlapping **Charters** to prevent blind spots and repetition across daily runs. Scale down if the application has few surfaces.

If the user specifies a focus area, assign all charters to that area across different lenses.

Otherwise, combine three slot types:

1. **Recent changes (1–2 slots):** Surfaces touched by commits since the last report. Skip if no code changed.
2. **Rotation (1–3 slots):** `(Surface, Lens)` pairs never covered, or covered longest ago in prior Coverage Logs.
3. **Wildcard journey (1 slot):** One end-to-end user journey across multiple surfaces to catch seam bugs.

Use the five **Lenses** in `references/hunter.md`:

- `Core Flows & Inputs`
- `State & Navigation`
- `Errors & Resilience`
- `Layout & Accessibility`
- `Data & Contracts`

If the application has only 1 or 2 surfaces, cover all surfaces using different lenses.

### 5. Spawn Hunter Subagents

Spawn one Hunter subagent per charter in parallel.

Give each Hunter:

- Instruction to read and follow `.agents/skills/skill-bug-hunt/references/hunter.md`.
- The base URL of the running application.
- Its exact charter (assigned surface or wildcard goal, plus lens).
- A unique browser session name (`hunter-1`, `hunter-2`, etc.).
- Titles of known open bugs on that surface so it ignores exact duplicates.

### 6. Deduplicate Candidates

Collect all **Candidate** bugs from the Hunters.

- Merge duplicates found by different Hunters, keeping the clearest steps.
- Remove exact duplicates of open bugs from recent reports. Record their prior IDs as skipped duplicates.

If zero candidates remain, skip Step 7 and write the report.

### 7. Spawn Independent Verifier Subagent

Spawn a Verifier subagent in a fresh context. Never reuse a Hunter as a Verifier. If there are more than 6 candidates, split them across parallel Verifiers (up to 6 per Verifier).

Give each Verifier:

- Instruction to read and follow `.agents/skills/skill-bug-hunt/references/verifier.md`.
- The base URL of the running application.
- A unique browser session name (`verifier-1`, `verifier-2`, etc.).
- **Only** the candidate bug drafts (title, severity, surface, environment, preconditions, steps, expected and actual behaviour). Do not pass code snippets or Hunter commentary.
- The screenshot output folder: `bug-reports/assets/YYYY-MM-DD/`.

### 8. Write the Report

1. Keep only `CONFIRMED` bugs. Discard all `REJECTED` candidates.
2. Sort confirmed bugs by severity: `Critical`, `High`, `Medium`, `Low`.
3. Write the report using `.agents/skills/skill-bug-hunt/references/report-template.md`.
4. Follow `.agents/skills/skill-documentation/SKILL.md` for clear, concise wording.
5. Save to `bug-reports/YYYY-MM-DD.md` (or a path requested by the user). If today's file already exists, append `-2`, `-3`, etc.
6. Confirm no root causes, code diagnoses, or fix suggestions appear anywhere in the report.

### 9. Clean Up

1. Close any leftover `playwright-cli` sessions.
2. If you started the application in Step 1, stop it. Leave it running if it was already up.
3. Reply to the user with the report path and severity totals.
