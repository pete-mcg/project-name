---
title: Development workflow
---

# Development workflow

## Releases

Follows **SemVer** (Major.Minor.Patch) and managed with **Release Please**

```
fix: -> patch
feat: -> minor
BREAKING CHANGE / ! -> major
Other prefixes ignored
```

- Is setup to allow for pre-releases, to maintain v0 major.
- "fix" is strictly interpreted as "fix to something **already** released". For fixes to something not yet released, use chore.

---

## Pull Requests

- Adhere to the Pull Request template (`.github/pull_request_template.md`).
- **Write small pull requests:** Aim to create small, focused pull requests that fulfil a single purpose. Smaller pull requests are easier and faster to review and merge, leave less room to introduce bugs, and provide a clearer history of changes.
  - Aim for changes that can be reviewed in roughly 15-60 minutes.
  - Max LoC: 400. Over this, is by exception. Useful references:
    - https://graphite.com/guides/code-review-best-practices
    - https://smartbear.com/learn/code-review/best-practices-for-peer-code-review
    - https://google.github.io/eng-practices/review/developer/small-cls.html
- Before merges, the following must pass:
  - CI (quality gate passes)
  - PR Title Quality Check
  - Closed the issues identified by SonarCloud
  - Closed comments by GitHub Copilot

### Reviewing

> Reviewers: please consider these before approval.

- [ ] Does it pass all automated checks?
- [ ] Does it pass all non-automatable conventions (e.g. SLA functions, naming conventions)
- [ ] Is the approach reasonable? (e.g. not over-engineered)
- [ ] Is the PR focussed and fulfilling a single purpose?

### Commit Messages

**feature --> dev (squash merge)**

```
PR Title:
<Conventional Commit message>

PR Body:
<Follow Template>

Commit Title
<PR title> (#<PR Number>)

Commit Body:
<optional terse enumeration from PR body>
```

**dev --> main (merge)**

```
PR Title:
chore: sync main with dev.

PR Body:
<Enumerate all PRs composed>

Commit Title:
<PR title> (#<PR Number>)

Commit Body:
<Empty>
```

---

## Branching Strategy

Git Flow branching strategy.

main <- dev <- feature | fix etc.

- feature -> dev are SQUASH MERGE only.
- dev -> main are MERGE only.
- hotfix -> main are SQUASH-MERGE only.

Descriptions:

- **main**
  - Contains Production code; each commit should represent a stable working version of the package.
  - Merges into this branch are _not_ to be squashed.
- **dev**
  - Primary integration branch for all new code.
  - Preferred method is squash-merge, unless the source branch is cleaned (follows conventional commits) and merge may be permitted.
- **feature**
  - Used to incorporate new code into the development branch.

**Hotfix Process:**
Create hotfix branch off of main. Raise a PR into main and development.

```
ISA-1504-HOTFIX branch -> PR -> main -> merge
ISA-1504-HOTFIX branch -> PR -> development -> merge
```

Then, delete the hotfix branch.

> Do NOT merge `main` into `dev` just to "catch up". This risks pulling production / release history, tags-related commits, merge structure etc, and leaves non-linear history.
> Do not be confused if `main` is ahead of `dev`. Their commit history does not need to align; it's the code that must be aligned.

---

## Dependabot

If a dependabot branch is behind `dev`, comment `@dependabot rebase` within the respective dependabot PR; otherwise, it will rebase itself at the set schedule set in the `.github/dependabot.yml`. If the packages have been since updated since the PR was opened and you do `@dependabot rebase`, dependabot will respond "Looks like these dependencies are up-to-date now, so this is no longer needed." and close the PR automatically.

---

## CI/CD

### CI

> CI pipeline tasks are ordered to fail as early as possible. Very fast checks first before expensive checks.

- Runs on every pull request.
- Runs on every push to `dev` or `main`.
- Ensures that tests pass.
- Uses SonarQube Cloud Automatic Analysis independently of this workflow.
- Builds the wheel and source distribution.

Must be run as part of every pull request and push to development or main branches.

#### Exporting SonarQube Cloud issues

1. Sign in to SonarQube Cloud and open the [issues API URL](https://sonarcloud.io/api/issues/search?componentKeys=YOUR_PROJECT_KEY&ps=500&p=1), replacing `YOUR_PROJECT_KEY` with the `id` value in your project's dashboard URL.
2. Save the JSON response.
3. Check `paging.total`. Each page contains up to 500 issues; if needed, repeat with `p=2`, `p=3`, etc., saving each page separately.

Security Hotspots require a [separate export](https://sonarcloud.io/api/hotspots/search?projectKey=YOUR_PROJECT_KEY&ps=500&p=1), using the same project key.

## Quality checks

Run `task ci` from the repository root or run the same checks individually.

```shell
uv sync --locked
uv run ruff check src tests
uv run ruff format --check src tests
uv run deptry .
uv run ty check
uv run pytest --cov
uv build
```
