---
name: 08-root-cause
description: ONLY use this when the user EXPLICITLY calls `/task-execute`, and under no other condition.
disable-model-invocation: true
---

Issue: `TASK.md`

It is your task to resolve the issue detailed in the given file. Follow the instructions below:

# Philosophy

Random fixes waste time and create new bugs. Quick patches mask underlying issues.

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

**Violating the letter of this process is violating the spirit of debugging.**

# Instructions

## Step 1. Orient

Lightly explore the codebase around the issue.

## Step 2. Plan

Write a sequential plan on how you intend to deterministically identify the **root cause** within the code base, based on best practice. The plan should be a checklist that you can execute.

- Do **not** execute this play before confirming with the user.
- The plan is for identifying the root cause, **not** planning the solution.