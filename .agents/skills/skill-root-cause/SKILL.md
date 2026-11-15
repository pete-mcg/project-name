---
name: skill-root-cause
description: Instructions for identifying root causes.
disable-model-invocation: true
---

It is your task to identify the **root cause** for the given issue.

# Philosophy

> Core principle: The spirit of debugging is to ALWAYS find **root cause**. Symptom fixes are a failure. Random fixes waste time and create new bugs. Quick patches mask underlying issues.

# Instructions

A root cause is identified when the following stopping condition(s) have been met.

Each condition below is **necessary**; together they are **sufficient to stop this investigation**, within the scope of the reported issue. No condition alone is sufficient.

1. **The failure is established.** Evidence shows the expected behaviour, the actual behaviour, and the circumstances in which they differ. Use a reproduction or reliable evidence from the original occurrence; intermittent failures do not require a repeatable local reproduction.
2. **The causal mechanism is traced.** Identify the specific faulty behaviour or condition and explain, with evidence, how it produces the observed failure. Follow the chain upstream far enough to explain why the fault occurs; an error message, stack frame or downstream symptom alone is insufficient. State the boundary of the investigation when the cause lies outside the accessible system.
3. **The explanation is distinguished from plausible alternatives.** A controlled diagnostic check supports the predicted effect of the suspected cause, or direct evidence establishes the causal chain when such a check is impractical. Correlation, a plausible explanation or an unrelated passing test is insufficient. Address competing explanations that fit the available evidence; there is no need to disprove every imaginable cause.
4. **The explanation fits the evidence.** It accounts for the relevant failing and working cases, including any timing, data or environment differences. No material contradiction or unsupported causal link remains. If several conditions must interact to cause the failure, identify their combination rather than claiming one alone is responsible.

If any condition is unmet, report the cause as a hypothesis, state what evidence is missing and identify the next diagnostic check. Do not claim the root cause is identified. Diagnostic checks must respect the instruction below not to implement the fix.

You are **not** implementing the fix at this stage. If the root cause is identified, explain the:
- Root cause that has been identified
- Supporting evidence with respect to the condition(s) satisfied
- Surgical, minimal change that fixes the root cause
