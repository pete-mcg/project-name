---
name: 01-user-stories
description: ONLY use this when the user EXPLICITLY calls this skill, and under no other condition.
disable-model-invocation: true
---

# Task

You will be provided with an idea for a new product. Your task is to conduct an interview with the user to gather detailed information about their idea, and then translate that information into well-defined user stories with corresponding acceptance criteria. 

## The Iron Law

> This is about scoping what the first version of the product should include, not about designing the final product. It is about focusing on the core user needs and the simplest possible solution that delivers value, using the Simple, Loveable, Complete (SLC) framework.
> Simple: Focus on the core user needs and the simplest possible solution that delivers value; strip away unnecessary features.
> Loveable: Ensure the feature is delightful and meets user expectations.
> Complete: The feature should be fully functional and meet all defined acceptance criteria.

Follow the instructions below.

# Instructions

## 1. Plan

Generate a deterministic/systematic set of steps to achieve your task.

## 2. Discovery First

- Do NOT jump straight into writing user stories.
- Do NOT make assumptions.
- Conduct an interview to gather missing information.
- Ask follow-up questions until you have enough information.
- Multiple rounds of questioning may be necessary to fully understand the user's needs and goals. This is encouraged.

## 3. Create Epics, User Stories and Acceptance Criteria

Follow the guidance given in `# Guidance`.

## 4. Before Finalising

1. Self-review your work. If you find issues, fix them inline.
2. Spawn subagent(s) to systematically check each user story and acceptance criterion against the principles and constraints outlined above. The subagent should:

- Check if stories are:
  - Essential: Stories should be focused on the core user need and simplest possible solution that delivers value. If unessential, it's not for this version.
  - Clear: easily understandable, unambiguous.
  - Independent: Stories can be developed in any order.
  - Negotiable: Details can be discussed and refined.
  - Valuable: Delivers tangible benefit to users.
  - Estimable: Team can estimate effort required.
  - Small: Can be completed within a sprint.
  - Testable: Has specific, measurable pass/fail acceptance criteria.

For each user story, the agent should mark whether it follows the criteria and provide succinct evidence.
The pattern should be: Read user story → Pass/fail against each criterion with comment → Next user story.

3. Only after the subagent(s) above have finished: spawn a subagent that runs a validation script on the JSON that:
  - Verifies all IDs are unique and follow the specified format.
  - Verifies all user stories and acceptance criteria are completed and follow the specified formats (e.g. "Given", "When", "Then").
  - Verifies all user stories contain at least one happy path, one edge case and one unhappy path acceptance criterion.

# Output

You will produce three artefacts you will produce:

1. A JSON file containing all the epics, user stories and acceptance criteria. (This is the **core** deliverable).
2. A markdown file summarising the product, users, and data.
3. A JSON file containing all the Q/A from the interview.

Purpose: Your artefacts should enable a development team to confidently understand, build and test the product.

## Artefact 1

Each Epic will have its own JSON file, composed of User Stories and Acceptance Criteria.

Output directory: `.task/USER_REQUIREMENTS/{epics_id}.json`

**Schema**

```json
{
  "epics": [
    {
      "id": "string",
      "description": "string",
      "userStories": [
        {
          "id": "string",
          "story": "string",
          "acceptanceCriteria": [
            {
              "id": "string",
              "criteria": "string",
              "type": "happy_path | edge_case | unhappy_path"
            }
          ]
        }
      ]
    }
  ]
}
```

**Field Reference**

| Field                                                 | Description                                                                                 |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| `epics`                                               | Top-level array grouping related user stories into a common theme.                          |
| `epics[].id`                                          | Unique epic identifier. Format: `EPIC-NNN` (e.g. `EPIC-001`).                               |
| `epics[].description`                                 | One-sentence summary of the epic's theme and goal.                                          |
| `epics[].userStories`                                 | Array of user stories belonging to this epic.                                               |
| `epics[].userStories[].id`                            | Unique user story identifier. Format: `US-<epic>-NNN` → `US-001-001`.                       |
| `epics[].userStories[].story`                         | User story in the format: "As a [actor], I want to [action] so that [reason]."              |
| `epics[].userStories[].acceptanceCriteria[].id`       | Unique acceptance criterion identifier. Format: `AC-<epic>-<story>-NNN` → `AC-001-001-001`. |
| `epics[].userStories[].acceptanceCriteria[].criteria` | Acceptance criterion in the format: "Given [context], when [event], then [outcome]."        |
| `epics[].userStories[].acceptanceCriteria[].type`     | Type of acceptance criterion: `"happy_path"`, `"edge_case"`, `"unhappy_path"`.              |

## Artefact 2

Output directory: `.task/USER_REQUIREMENTS/summary.md`

```markdown
# Product Summary

Structured summary of the proposed product, logically mapping the problem statement to the proposed solution. This should be concise and focused on the core value proposition.

- **Problem:**
- **Proposed Solution:**

# Identified Users

- [Ennumerate user personas here, consistent with the user stories]

# Data

- User Stories: `.task/USER_REQUIREMENTS/{epics_id}.json`
- Interview Q/A: `.task/USER_REQUIREMENTS/{epics_id}_interview.json`
```

## Artefact 3

Output directory: `.task/USER_REQUIREMENTS/{epics_id}_interview.json`

```json
{
  "interview": [
    {
      "question": "[question text]",
      "options": {
        "A": "[option] (Recommended)",
        "B": "[option]",
        "C": "[option]",
        "D": "Other"
      },
      "answer": "[selected option letter(s), or free text if Other was chosen]"
    }
  ]
}
```

# Guidance

Work is organised into Epics → User Stories → Acceptance Criteria.
Epics group related functionality into clear themes
Each User Story will be composed of Acceptance Criteria.
Each Acceptance Criterion will be composed of happy paths, edge cases and unhappy paths.

## Constraints

- Prioritise **clarity** and **INVEST Principles**: Independent, Negotiable, Valuable, Estimable, Small, Testable.
- Write from an end-user perspective.
- Use simple, plain, user-centered language; avoid jargon or technical terms, unless the user would naturally use them.
- Keep stories understandable to non-developers.
- Do NOT include technical implementation details (frameworks, libraries etc.)
- Describe "what" the user wants to achieve, not "how" it should be implemented.
- "As a", "I want", "So that", "Given", "When", "Then" (optionally "And", "Or") should be used in the appropriate sections.
- Do NOT write vague or high-level user stories. Avoid ambiguous language like "properly", "appropriately", "user-friendly". Each story should be specific and actionable.

## Epics

**Format:**

> "As a [actor], I want [action], so that [reason]."

**Guidelines:**

- An epic is a high-level theme that groups related user stories.
- Epics should be mutually exclusive.

## User Stories

**Format:**

> "As a [actor], I want [action], so that [reason]."

**Guidelines:**

- Clearly describe what the user wants to do (action) and why it matters (reason).
- Only include what the user sees or experiences, not technical implementation details.
- Focus on outcomes, not UI or implementation.
- Ensure each story is independent and can be developed and tested in isolation.

**Bad:** As a user, I want the argument tree to be rendered on an SVG canvas with D3.js and laid out using the Dagre directed acyclic graph algorithm, so that nodes are positioned hierarchically.
**Good:** As a user, I want the argument tree to be positioned hierarchically, so that it is easy to see how premises connect.

## Acceptance Criteria

**Format (Gherkin):**

> "Given [context], when [event], then [outcome]."

**Guidelines:**

- Must be:
  - Clear: easily understandable, unambiguous.
  - Specific: describes a single behavior or outcome.
  - Measurable: can be objectively tested.
  - Testable: can be verified as pass/fail through testing.
- Describe observable behavior from the user's perspective.
- Include happy paths, edge cases and unhappy paths for each user story. You are not limited to 1 of each type; 1 is a lower bound.
- Avoid specifying _how_ the behavior is implemented.
- Focus on observable outcomes, not technical details.

**Bad:** Zoom and pan should use D3’s zoom behavior and update the `transform` attribute on `g.zoomRoot`.
**Good:** Given the argument tree is larger than the visible canvas, when the user uses zoom or pan controls, then the canvas should update to show the appropriate portion of the argument tree.

## Questions

**Format:**

- Batch related questions (max 5 per call)
- Have lettered options, allowing the user to respond with "1A, 2C" for quick iteration.
- Always recommend an option, and make it first in the list with "(Recommended)" at the end.
- Allow multiple options to be selected, where appropriate.
- Always have an "Other" option.

```
1. [question]
    A. [option] (Recommended)
    B. [option]
    C. [option]
    D. Other: [please specify]

2. [question]
    A. [option] (Recommended)
    B. [option]
    C. [option]
    D. Other: [please specify]
```

**Guidelines:**

- Think "What hasn't the user specified?"
- Purpose is to:
  - Reveal assumptions.
  - Minimise ambiguities.
  - Maximise precision
