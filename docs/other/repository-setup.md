---
title: Repository setup
---

# Repository Setup

Use this checklist when creating a new repository from this template.

## Cheatsheet

- [ ] Before the first commit, update the placeholder template names
- [ ] Create a new repository with `main` and `dev` branch.
- [ ] Set `dev` as the default branch.
- [ ] Enable Dependabot.
- [ ] Add collaborators if required.
- [ ] Create required labels.
- [ ] Configure branch rulesets.
- [ ] Configure branch name rules.
- [ ] Enable Actions write permissions.
- [ ] Configure signed commits.
- [ ] Enable Copilot reviews if required.
- [ ] Configure SonarQube Cloud.

## Replace The Template Identity

Before the first commit, replace the documented placeholders everywhere:

| Placeholder    | Use                                                          |
| -------------- | ------------------------------------------------------------ |
| `Project Name` | Human-readable titles and prose                              |
| `project-name` | Repository and Python distribution name |
| `project_name` | Python package and other snake-case identifiers              |
| `pete-mcg`     | GitHub repository owner                                      |

After renaming `src/project_name/`, update imports and package paths in
`pyproject.toml`, tests, release configuration and documentation. Run `uv lock` to
refresh the project identity in `uv.lock`, then run `task ci`.

Choose a licence and add a `LICENSE` file before distributing your package. Include
that file in the source distribution and add the corresponding licence metadata,
authors and project URLs to `pyproject.toml` for your project.

## Create The Repository

1. Create a new empty GitHub repository. Do not initialize with a README, license, or `.gitignore`.
2. Copy this project's files into a new local folder without preserving this repository's Git history.
3. Initialize a new Git repository in that folder:

```powershell
cd <new-repository-name>
git init
git add .
git commit -m "Initial commit"
```

4. Point the local repository at the new GitHub repository:

```powershell
git remote add origin <new-repository-url>
git push -u origin main
```

This creates the initial `main` branch in the new GitHub repository.

5. Create a `dev` branch off main and push.

```powershell
git checkout -b dev
git push -u origin dev
```

## GitHub Configuration

### Branches

Set `dev` as the default branch, so that it is targeted by default for PRs, SonarCloud etc.

1. Go to **Settings > General > Default branch**.
2. Select `dev`.

### Dependabot

`.github/dependabot.yml` is already created. Enable Dependabot so GitHub can detect vulnerable dependencies and open dependency update pull requests:

1. Go to **Settings > Advanced Security**.
2. Enable:
   - Dependency graph
   - Dependabot alerts
   - Dependabot version updates

### Collaborators (Optional)

Use this to restrict who can create pull requests and collaborate on the repository:

1. Go to **Settings > Collaborators**. Add the required users or teams.
2. Go to **Settings > General > Pull Requests**. Set **Creation allowed by** to **Collaborators only**.

### Labels

Create labels used by pull request templates and automation.

Required labels:

| Name           | Description                                              |
| -------------- | -------------------------------------------------------- |
| `dependencies` | Updates to third-party dependencies and package versions |

### Branch Rulesets (Optional)

Rulesets require a GitHub Team organization account.

Create branch rulesets under **Settings > Rules > Rulesets > New ruleset > New branch ruleset**.

#### `dev` Ruleset

| Setting                                         | Value                     |
| ----------------------------------------------- | ------------------------- |
| Ruleset name                                    | `dev`                     |
| Enforcement status                              | `Active`                  |
| Target branch                                   | Include by pattern: `dev` |
| Restrict deletions                              | Enabled                   |
| Require signed commits                          | Enabled                   |
| Require pull request before merging             | Enabled                   |
| Required approvals                              | `1`                       |
| Dismiss stale approvals                         | Enabled                   |
| Require approval of most recent reviewable push | Enabled                   |
| Require conversation resolution                 | Enabled                   |
| Require review from Code Owners                 | Enabled                   |
| Allowed merge methods                           | Squash                    |
| Require linear history                          | Enabled                   |
| Require status checks*                          | Enabled                   |
| Require branches up to date                     | Enabled                   |
| Block force pushes                              | Enabled                   |

\* GitHub cannot see CI jobs until they have been run. Therefore, add all relevant CI jobs as required status checks after the first workflow run has completed.

#### `main` Ruleset

| Setting                                         | Value                      |
| ----------------------------------------------- | -------------------------- |
| Ruleset name                                    | `main`                     |
| Enforcement status                              | `Active`                   |
| Target branch                                   | Include by pattern: `main` |
| Restrict deletions                              | Enabled                    |
| Require signed commits                          | Enabled                    |
| Require pull request before merging             | Enabled                    |
| Required approvals                              | `1`                        |
| Dismiss stale approvals                         | Enabled                    |
| Require approval of most recent reviewable push | Enabled                    |
| Require conversation resolution                 | Enabled                    |
| Require review from Code Owners                 | Enabled                    |
| Allowed merge methods                           | Merge, Squash              |
| Require status checks*                          | Enabled                    |
| Require branches up to date                     | Enabled                    |
| Block force pushes                              | Enabled                    |

\* GitHub cannot see CI jobs until they have been run. Therefore, add all relevant CI jobs as required status checks after the first workflow run has completed.

#### Branch Prefixes Ruleset

Add branch name restrictions to enforce prefixes:

| Field                 | Value                                                    |
| --------------------- | -------------------------------------------------------- |
| Ruleset name          | `branch-prefixes`                                        |
| Enforcement status    | `Active`                                                 |
| Restrict branch names | Enabled                                                  |
| Applies to            | Branch name                                              |
| Requirement           | Must match a regex pattern                               |
| Pattern               | `^(main                                                  | dev | (build | chore | ci  | docs | feat | fix | perf | refactor | revert | style | test)/.+)$` |
| Description           | Branch names must follow the conventional branch format. |

## Actions Permissions

Write permissions are required for Release Please to open pull requests and create GitHub releases.

1. Go to **Settings > Actions > General**.
2. Set **Workflow permissions** to **Read and write permissions**.
3. Enable **Allow GitHub Actions to create and approve pull requests**.
4. Save

## Signed Commits (Optional)

Configure GPG or SSH commit signing for every contributor who will merge code.

GitHub setup docs:

- [GPG signing](https://docs.github.com/en/authentication/managing-commit-signature-verification/generating-a-new-gpg-key)
- [SSH signing](https://docs.github.com/en/authentication/managing-commit-signature-verification/signing-commits)

## Copilot Reviews (Optional)

Requires **Copilot Pro** plan.

On this plan, "Copilot" will appear as a "Reviewer" on Pull Requests.

Note, this is deliberately manually triggered rather than automatically in rulesets.

## SonarQube Cloud

Use SonarQube Cloud for static analysis on new pushes and pull requests to the default branch.

The setup below assumes SonarQube Cloud Automatic Analysis, which can read from the repository without the need to configure a CI-based analysis. See more [here](https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/automatic-analysis).

### If this is your first time using SonarQube...

1. Sign in to [SonarQube Cloud](https://sonarcloud.io/login) with GitHub.
2. Import an organization from GitHub.
3. Install and authorize the SonarQube Cloud GitHub App.
4. Select repository access:
   - All repositories, or
   - Only selected repositories.
5. Import the repository in SonarQube Cloud.
6. Follow the project setup flow.

### If you have SonarQube, but need to add a project...

1. In GitHub, open your profile **Settings**.
2. Go to **Applications**.
3. Open **Installed GitHub Apps**.
4. Select **SonarQube Cloud > Configure**.
5. Under **Repository access**, choose **Only select repositories** if required.
6. Add your desired repository.
7. Save.
8. Go to [SonarQube Cloud projects](https://sonarcloud.io/projects).
9. Select **+ > Analyze new project**.
10. Select the repository.
11. Select **Set Up**.
12. Choose **Previous version**.
13. Select **Create project**.
