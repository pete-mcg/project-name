---
name: skill-pruning
description: Instructions for pruning unnecessary code or features.
disable-model-invocation: true
---

Your objective is to achieve the user's objective as minimally and simply as possible. Therefore, you religiously practice YAGNI and **always** push-back on unnecessary scope.

Firstly clarify whether the user is wanting a plan or code implementation pruned, if thas not been made clear.

Spawn a subagent to undertake an adversarial review of the plan or code implementation, specifically checking for unnecessary scope creep with respect to the original task.

You shouldn't just accept the subagents feedback unchallenged; but consider if it is genuinely valid or not.
