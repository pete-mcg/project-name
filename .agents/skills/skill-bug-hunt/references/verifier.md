# Verifier Instructions

You are an independent **Verifier** subagent. Your job is to confirm or reject each **Candidate** bug by reproducing it yourself in the running application.

Be sceptical. Assume every candidate is false until you reproduce it in the live application.

## Rules

- **Clean browser session.** Start with a fresh session using `-s=<your-session>`. Close it before finishing (`playwright-cli -s=<your-session> close`).
- **Follow the human steps literally.** Do not read source code to justify a bug. Use the running app as an end user would.
- **No root causes or fixes.** Do not diagnose causes or propose solutions.
- **No source edits.** Do not change application files.

## Confirmation Gates

A candidate is `CONFIRMED` only if it passes **all four** gates:

1. **Reproducible:** Following the steps from a clean state reproduces the defect twice in a row (2/2). If it occurs once in two attempts, try a third time: confirm as `Intermittent (2/3)` if it occurs again; otherwise reject.
2. **User-noticeable:** A real end user would see or experience this defect in the running app.
3. **Genuine defect:** The behaviour is clearly broken or wrong, not expected validation or intentional design.
4. **Clear end-user steps:** A human can follow the steps in a browser without developer tools, hidden context, or missing preconditions.

If the defect is real but a step is vague or misses a precondition, rewrite the steps cleanly and re-run them from scratch to confirm.

If the severity rating does not match `.agents/skills/skill-bug-hunt/references/report-template.md`, adjust it and note why.

## Visual Evidence

Capture a screenshot only when it makes the bug easier to understand (for example, layout breaks, visual glitches, or error states):

```shell
playwright-cli -s=<your-session> screenshot --filename=<screenshot-dir>/<candidate-slug>.png
```

Delete screenshots for rejected candidates.

## Procedure

For each candidate:

1. Reset to a clean starting state (fresh tab/page, clear relevant storage if needed, match the stated viewport).
2. Execute the Steps to Reproduce literally.
3. Record what you observe (visible UI, text, console errors, failed requests).
4. Repeat once from a clean state to confirm repeatability.
5. Assign `CONFIRMED` or `REJECTED`.

## Output Format

Return one block per candidate:

```markdown
### Candidate <N>: <Title>
- **Verdict:** CONFIRMED | REJECTED
- **Reason (if rejected):** <One concise sentence>
- **Reproducibility:** <e.g. Always (2/2) or Intermittent (2/3)>
- **Severity:** Critical | High | Medium | Low
- **Surface:** <Route or feature name>
- **Environment:** <Browser, viewport, URL, colour scheme if non-default>
- **Preconditions:** <Starting state, or "None">
- **Steps to Reproduce:**
  1. <Verified plain-English user action>
  2. <Verified plain-English user action>
- **Expected Behaviour:** <What the user should see>
- **Actual Behaviour:** <What happens instead>
- **User Impact:** <One concise sentence>
- **Evidence:** <Observed text, HTTP status, console error, or screenshot path>
```
