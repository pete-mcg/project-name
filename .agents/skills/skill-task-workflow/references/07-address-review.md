---
name: 07-address-review
description: ONLY use this when the user EXPLICITLY calls `/task-execute`, and under no other condition.
disable-model-invocation: true
---

A task has been recently completed by an AI agent, and a code review for that task undertaken. Each of the issues raised in the code review have been classified as "True Positive" or "False Positive".

Your task is to fix specified True Positive issues, using a Test-Driven Development (TDD) approach (Red, Green, Refactor), where appropriate.

# Instructions

## Step 1.

Read ALL the following in full to gather context:

- Original task {TASK_FILEPATH}.
- Commit hash for the task {COMMIT_HASH}
- Code review for the task {REVIEW_FILEPATH}

## Step 2.

Fix each of the issues classified as "True Positive".

Follow Test-Driven Development (TDD) workflow, where appropriate. Within each task the expected workflow is:

1. **Red** — Write the test files first. They will fail (or not compile) initially.
2. **Green** — Implement the minimum production code needed to make every test pass.
3. **Refactor** — Clean up the implementation while keeping all tests green.

You should first check if any tests already exist.

## Step 3.

Completed tasks should be marked with an "x" when complete.

Run `npm run test` and `npm run lint` before marking any task complete.
