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

- Adhere to the [Pull Request template](https://github.com/pete-mcg/fast-api-react-template/blob/main/.github/pull_request_template.md).
- **Write small pull requests:** Aim to create small, focused pull requests that fulfill a single purpose. Smaller pull requests are easier and faster to review and merge, leave less room to introduce bugs, and provide a clearer history of changes.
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
- [ ] Is the PR focussed and fulfiling a single purpose?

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

## Deployment Environments

Intended deployment environments:

- **Production**: live user facing application.
- **Staging**: customer facing deployment - usually used for feature previews and UAT.
- **Testing**: stable internal deployment - usually used to QA new features and changes as part of the development cycle.
- **Development**: unstable internal deployment.

---

## Branching Strategy

Git Flow branching strategy.

main <- dev <- feature | fix etc.

- feature -> dev are SQUASH MERGE only.
- dev -> main are MERGE only.
- hotfix -> main are SQUASH-MERGE only.

Descriptions:

- **main**
  - Contains Production code; each commit should represent a stable working version of the app.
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

## Packages

Three packages:

- playground (uses any branch tagged with commit hash)
- dev (uses dev branch tagged with commit hash)
- prod (uses main branch tagged with release)

---

## Dependabot

If a dependabot branch is behind `dev`, comment `@dependabot rebase` within the respective dependabot PR; otherwise, it will rebase itself at the set schedule set in the `.github/dependabot.yml`. If the packages have been since updated since the PR was opened and you do `@depandabot rebase`, dependabot will respond "Looks like these dependencies are up-to-date now, so this is no longer needed." and close the PR automatically.

---

## CI/CD

### CI

> CI pipeline tasks are ordered to fail as early as possible. Very fast checks first before expensive checks.

- Runs on every pull request.
- Runs on every push to `dev` or `main`.
- Ensures that code builds or transpiles.
- Ensures that tests pass.
- Uses SonarQube Cloud Automatic Analysis independently of this workflow.
- Ensures that publish artefact(s) can be created (i.e. container image is created **but not published**)

Must be run as part of every pull request and push to development or main branches.

#### Exporting SonarQube Cloud issues

1. Sign in to SonarQube Cloud and open the [issues API URL](https://sonarcloud.io/api/issues/search?componentKeys=YOUR_PROJECT_KEY&ps=500&p=1), replacing `YOUR_PROJECT_KEY` with the `id` value in your project's dashboard URL.
2. Save the JSON response.
3. Check `paging.total`. Each page contains up to 500 issues; if needed, repeat with `p=2`, `p=3`, etc., saving each page separately.

Security Hotspots require a [separate export](https://sonarcloud.io/api/hotspots/search?projectKey=YOUR_PROJECT_KEY&ps=500&p=1), using the same project key.

### CD

- Artefact generation (e.g. container builds) must be manually triggered so as to avoid unnecessary actions usage and clutter in repositories (see `publish-playground-image.yml` for example).
- Automatic deployment (using GitHub actions) may be configured (see `deploy.yml`)

---

## Linters

A lot of time can be spent configuring the rules for the linter.
The philosophy here is to use the defaults configured by the creators -- the presumed subject matter experts -- and then add additional rules as required.

### Backend

Out of the box, Ruff (0.15.17) enables a set of rules; in `preview` mode which our config is set to, this default ruleset is being expanded.

Our linter is configured to use the `preview` default ruleset, and extended with the following rules:

- `D` (docstrings)
- `N` (naming)
- `C901` (complexity)
- `PLR1702` (nesting)

### Frontend

Out of the box, oxlint (1.64.0) `warns` on every rule that is in the "correctness" category from the following built-in plugins:

- eslint
- unicorn
- typescript
- oxc

By default, those in the "correctness" category are set to `warn`.

We modify this to include a greater number of built-in plugins...

- react
- jsx-a11y
- import

And across more categories each set to `error`...

- suspicious
- perf
- style

And extended with the following rules...

- `complexity`
- `max-depth`

Rationale: consistency with `Ruff` defaults.

---

## A note on Line-Endings

You will see three different files for controlling line-endings within the repository.

Rationale:

1. We do not want commits which are just lines changes. This is just noise.
2. We do not want unstaged changes to appear, which then disappear when they are staged.

**[.gitattributes](../../.gitattributes)**

- Applies when: a file is **staged**.
- What it does: Git converts the line endings to LF (if not already).

> Note: Does not convert the file saved _on your disk_ to LF. Only how Git manages that file in its index. In other words, Git will treat the file as an LF if someone clones the repo later.
> Verdict: Important & keep. Prevents files from being committed with CRLF that, either haven't been formatted (because the formatter hasn't been ran), or are out of scope for the formatters (see below).

**Formatters**

- Applies when: the **formatter is ran**.
- What it does: among other things configured, it converts the line endings. By default:
  - Oxfmt defaults to "LF"
  - Ruff defaults to the first type it detects in a file: LF in an LF file; CRLF in a CRLF file. Can set to LF using `line-ending = "lf"` if desired.

> Note: `task ci` checks formatting, it doesn't run the formatter. Oxfmt will fail for a CRLF file because it expects LF; Ruff will presently not fail, as its default is to preserve the file's line-ending style.
> Verdict: Important & keep. Have currently added `line-ending = "lf"` to `pyproject.toml`.

**[.editorconfig](../../.editorconfig)**

- Applies when: a file is **saved** in a compatible editor (e.g. Visual Studio Code).
- What it does: among other things configured, it converts the line endings to LF (if not already).

> Note: Only works if Visual Studio Code has the extension `editorconfig.editorconfig` installed.
> Verdict: Err on the side of removing. It needs an extension, and doesn't offer much benefit.

**Blind-spots of the formatters:**

| File                       | Formatter coverage                               |
| -------------------------- | ------------------------------------------------ |
| `.agents/`                 | Entire directory excluded by `adhoc:format-root` |
| `.dockerignore`            | Skipped by root Oxfmt                            |
| `.editorconfig`            | Skipped by root Oxfmt                            |
| `.env.e2e`                 | Skipped by root Oxfmt                            |
| `.env.example`             | Skipped by root Oxfmt                            |
| `.gitattributes`           | Skipped by root Oxfmt                            |
| `.github/CODEOWNERS`       | Skipped by root Oxfmt                            |
| `.gitignore`               | Skipped by root Oxfmt                            |
| `.sonarcloud.properties`   | Skipped by root Oxfmt                            |
| `Dockerfile`               | Skipped by root Oxfmt                            |
| `VERSION`                  | Skipped by root Oxfmt                            |
| `backend/.python-version`  | Skipped by Ruff                                  |
| `backend/pyproject.toml`   | Ruff does not format TOML                        |
| `backend/src/**/README.md` | Ruff formats Python code blocks only             |
| `backend/uv.lock`          | Generated uv lockfile, skipped by Ruff           |
| `frontend/.node-version`   | Skipped by frontend Oxfmt                        |
| `frontend/pnpm-lock.yaml`  | Generated pnpm lockfile, skipped by Oxfmt        |
| `frontend/src/**/.gitkeep` | Directory placeholders, skipped by Oxfmt         |
| `docs/assets/logo.png`     | Image asset                                      |
