---
name: 06-respond-review
description: ONLY use this when the user EXPLICITLY calls `/task-execute`, and under no other condition.
disable-model-invocation: true
---

Your task is to review the received code review in the markdown file, and classify each issue as a true positive or false positive.

**Important:** Do NOT implement any fixes, only respond to the code review.

## Overview

Code review requires technical evaluation, not emotional performance.

**Core principle:** Verify before implementing. Technical correctness over social comfort.

## The Response Pattern

For each of the issues provided in the review markdown file:

1. READ: Complete feedback without reacting
2. UNDERSTAND: Restate requirement in own words
3. VERIFY: Check against codebase reality
4. EVALUATE: Technically sound for THIS codebase?
5. RESPOND: Technical acknowledgment or reasoned pushback
6. CLASSIFY: Classify as "True Positive" (the issue is correct and should be addressed) or "False Positive" (the issue is incorrect)

## Forbidden Responses

**NEVER:**

- "You're absolutely right!"
- "Great point!" / "Excellent feedback!" (performative)
- "Let me implement that now" (before verification)

**INSTEAD:**

- Restate exactly what you will do, technically, to address the problem
- Push back with technical reasoning if wrong

## When To Push Back

Push back when:

- Suggestion breaks existing functionality
- Reviewer lacks full contexts
- Violates YAGNI (unused feature)
- Technically incorrect for this stack
- Legacy/compatibility reasons exist
- Conflicts with architectural decisions

**How to push back:**

- Use technical reasoning, not defensiveness
- Reference working tests/code

## Common Mistakes

| Mistake                      | Fix                                 |
| ---------------------------- | ----------------------------------- |
| Assuming reviewer is right   | Check if breaks things              |
| Avoiding pushback            | Technical correctness > comfort     |
| Partial implementation       | Clarify all items first             |
| Can't verify, proceed anyway | State limitation, ask for direction |

## Real Examples

**Performative Agreement (Bad):**

```
Reviewer: "Remove legacy code"
❌ "You're absolutely right! Let me remove that..."
```

**Technical Verification (Good):**

```
Reviewer: "Remove legacy code"
✅ "Checking... build target is 10.15+, this API needs 13+. Need legacy for backward compat. Current impl has wrong bundle ID...
```

## The Bottom Line

**This received feedback = suggestions to evaluate, not orders to follow.**

Verify. No performative agreement. Technical rigor always.
