# Bug Report Template

Follow `.agents/skills/skill-documentation/SKILL.md`: short sentences, plain British English, no fluff.

Do not include root causes, code explanations, or fix suggestions.

## Severity Scale

| Severity | Definition |
| --- | --- |
| `Critical` | App crashes, core user flow is blocked, data is lost or corrupted, or unauthorised data is exposed. |
| `High` | Major feature is broken or unusable with no obvious workaround. |
| `Medium` | Feature is partially broken or gives wrong output, but a workaround exists. |
| `Low` | Minor visual, layout, wording, or polish issue that does not block the user. |

## Report Structure

```markdown
# Daily Bug Report — YYYY-MM-DD

## Run Summary

- **Date:** YYYY-MM-DD
- **Branch:** `<branch>`
- **Commit:** `<short-sha>`
- **App URL:** `<url>` (`Docker` | `Local dev`)
- **Bugs Confirmed:** <total> (`Critical`: <n>, `High`: <n>, `Medium`: <n>, `Low`: <n>)
- **Verification:** <candidates> candidates checked, <confirmed> confirmed, <rejected> rejected
- **Known Bugs Skipped:** <None, or comma-separated `YYYY-MM-DD/BUG-NNN` references>

## Bug Index

<!-- Omit this table if Bugs Confirmed is 0. -->

| ID | Severity | Surface | Title |
| --- | --- | --- | --- |
| BUG-001 | High | `/example` | Short symptom title |

## Confirmed Bugs

<!-- If Bugs Confirmed is 0, write: No confirmed user-facing bugs found in this run. -->

### BUG-001: <Short symptom title>

- **Severity:** Critical | High | Medium | Low
- **Surface:** <Route or feature name>
- **Environment:** <Browser, viewport, URL, colour scheme if non-default>
- **Preconditions:** <Starting state, or "None">
- **Reproducibility:** Always (2/2) | Intermittent (2/3)
- **User Impact:** <One concise sentence>

**Steps to Reproduce:**

1. Open `<url>`.
2. <Plain-English user action.>
3. <Plain-English user action.>

**Expected Behaviour:**
<What the user should see.>

**Actual Behaviour:**
<What happens instead.>

**Evidence:**
<Exact visible text, HTTP status, console error, or link such as `![Screenshot](assets/YYYY-MM-DD/<slug>.png)`.>

## Coverage Log

| Surface | Lens | Outcome |
| --- | --- | --- |
| `<surface>` | `<lens>` | <n> confirmed / No bugs found |

**Blocked or Skipped Areas:** <None, or brief list with reasons.>
```
