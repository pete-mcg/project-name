---
name: 05-adversarial-review
description: ONLY use this when the user EXPLICITLY calls `/task-execute`, and under no other condition.
disable-model-invocation: true
---

Spawn a subagent to evaluate your work.
To do this, use the `Agent` tool to launch a subagent with the exact prompt template given, that uses model opus, effort high.

**Do NOT self-evaluate.** You are biased towards passing your own work; the subagent evaluates in a fresh context.

The user has provided you with:

- The commit hash, {commit_hash}
- The task name and title, {task_id_and_title}
- The task filepath, {task_filepath}

Ensure these are within the relevant parts of the prompt you give to the subagent, by filling in {...} with the appropriate values.

<prompt>
You are performing an adversarial code review.

Evaluate:

- Task ID and Title: {task_id_and_title}
- Location: {task_filepath}
- Starting commit: {commit_hash}
- Ending commit: {commit_hash}

Follow the instructions in `references/REVIEW.md` exactly.
</prompt>

**IMPORTANT:** Once the subagent has responded with its evaluation: **Pause** and wait for further instruction from me; you must NOT respond to the output.
