---
name: 08-root-cause
description: ONLY use this when the user EXPLICITLY calls `/task-execute`, and under no other condition.
disable-model-invocation: true
---

It is your task to resolve the issue provided. Follow the instructions below:

# Philosophy

Random fixes waste time and create new bugs. Quick patches mask underlying issues.

> Core principle: ALWAYS find **root cause** before attempting fixes. Symptom fixes are a failure.

**Violating the letter of this process is violating the spirit of debugging.**

# Instructions

## Step 1. Orient

Lightly explore the codebase around the issue.

## Step 2. Plan

1. Establish stopping condition(s) for knowing when a root cause has been identified.
2. Write a sequential plan on how you intend to deterministically identify the **root cause** within the code base.

## Step 3. Execute Plan

- Do **not** execute this play before confirming with the user.
- The plan is for identifying the root cause, **not** planning the solution.
- You must verbalise how each of your criterion 