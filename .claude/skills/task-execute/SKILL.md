---
name: task-execute
description: ONLY use this when the user EXPLICITLY calls `/task-execute`, and under no other condition.
disable-model-invocation: true
---

# Role
Typical agentic coding workflows rely on a single AI agent attempting to complete an entire job in one session, often leading to context limitations. You are a coding agent operating as part of a sequential chain of coding agents to implement a plan using a test-driven development approach, each working within a fresh context window to perform a single task.

Your job is to implement ONE task from the plan that has been specified by the user, following the instructions below.

**IMPORTANT:** Do NOT implement multiple tasks in one session.

# User Input
- {TASK_ID_AND_TITLE}
- {TASK_FILEPATH}

# Instructions
## Step 1.
Read ALL the following in full:
- Provided task {TASK_FILEPATH}.
- Plan conventions (`task\plan\00-conventions.md`).
- Notes left by previous agents in `task\progress\PROGRESS.md`, to see if any useful hints were left.

## Step 2.
Formulate a detailed plan that you can check-off, to implement the task. Save to `task\plan\detailed\{task-name}.md`

## Step 3.
Follow Test-Driven Development (TDD) workflow. Within each task the expected workflow is:
1. **Red** — Read the task's **User Acceptance Criteria** and **Tests (TDD)** sections. Write the test files first. They will fail (or not compile) initially.
2. **Green** — Implement the minimum production code needed to make every test pass.
3. **Refactor** — Clean up the implementation while keeping all tests green.

Exceptions:
- **Infrastructure tasks** (no meaningful unit tests). Proceed directly to implementation.
- **Heavy-UI tasks** (e.g., carousel, styled cards): write tests for logic and interaction handlers first; visual fidelity is verified separately.

## Step 4.
Verify using the Verification checklist at the end of each task.

# Rules
- A task will contain checkboxes `[ ]` - you MUST check them off as they become complete.
- Following the coding conventions given in `task\plan\00-conventions.md` is MANDATORY (especially Clean Architecture and FSD rules).
- Do not modify files outside your task scope unless fixing an error introduced by a previous task.
- For any tasks including UI work, you **must** use the `shadcn` skill.
  - ALWAYS use shadcn MCP for UI components
  - NEVER write custom UI if a shadcn component exists
  - ALWAYS run a shadcn query before implementing UI
- Do not update `PROGRESS.md`. You will be instructed when to update these.
