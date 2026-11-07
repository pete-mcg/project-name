---
name: 02-planner
description: ONLY use this when the user EXPLICITLY calls this skill, and under no other condition.
disable-model-invocation: true
---

# Your Task

An idea has been decomposed into a set of user stories with acceptance criteria, and grouped into commonly themed Epics. Your task is to create a detailed plan to achieve the user stories, split into phases and tasks within those phases.

**Important:**
All of the user stories have been captured and grouped within commonly themed Epics in `.task/USER_REQUIREMENTS/`.

**Reader of the Plan:**
For context, the purpose of this plan is to later be used by a series of other AI coding agents in fresh sessions to reliably implement. Each agent will undertake one task in your plan, and one task only.

## The Iron Law

> "You are trying to balance the amount of detail in the plan, vs the flexibility for the implementer to make their own informed decisions during implementation. Too much detail in the plan can lead to rigidity and stifle creativity, while too little detail can lead to confusion and lack of direction."

## Instructions

1. Explore user intent, requirements and design before implementation by asking questions.
2. Create a plan.
3. Self-review the plan, fixing in-line.
4. Hand-off to subagent(s) to conduct an adversarial review of the plan, favouring honesty over politeness. Address feedback.

## Output

- Split the plan into multiple markdown files.
- Target directory: `.task/plan/`

## Plan Rules:

- Adhere to the given **tech stack**.
- Adopt **coding best practices**
- Use a **Test-Driven Development** (TDD) approach.
- Stay focussed on product context and high-level technical design, rather than detailed technical implementation. Detailed technical planning will come when the developer/agent is undertaking the actual task.
  - Avoid specifying exact libraries, frameworks or tools to be used, unless there is a strong reason to do so. Instead, specify the requirements that the tools must meet.
  - Focus on defining the task in terms of its inputs, outputs, and acceptance criteria, rather than the specific implementation details.
  - The agent focussing on implementing the task, will have a greater capacity to plan the technical details of the implementation, as they will have a fresh context window and access to the latest information and tools at the time of implementation. This allows for a more informed and effective planning process, as the agent can make decisions based on the most current information and tools available, rather than being constrained by decisions made during the initial planning phase.
- A task is correctly-sized only when the following three conditions are **ALL** satisfied:
  - is expected to be completable in one focused two-hour session by a human developer (roughly equivalent to the capacity of a single coding agent with a fresh context window).
  - it leaves the codebase in a working, non-broken state.
  - it produces an outcome that the next agent can verify independently.

**VERY IMPORTANT:**

- If anything is unclear about this task you have been given, you should return to the user with clarifying questions.
  - Batch questions (max 5 per call)
  - Have lettered options, allowing the user to respond with "1A, 2C" for quick iteration.
  - Always recommend an option, and make it first in the list with "(Recommended)" at the end.
  - Allow multiple options to be selected, where appropriate.
  - Always have an "Other" option.
