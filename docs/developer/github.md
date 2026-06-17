# GitHub Setup

To be followed on initial setup of GitHub repository.

## Create `dev` branch
After committing your code to `main`, create a new branch `dev`.

## Set Default Branch
Used for PRs, SonarQube etc.
1. Settings > General > Default Branch > Select `dev`.

## OPTIONAL: Set Collaborators
1. Settings > Collaborators > Add people > `[Insert as required]`
2. General > Pull requests > "Creation allowed by:" > "Collaborators only".

## OPTIONAL: Create Custom Labels
Create labels to be used by PRs. This is currently read by `pull_request_template.md`.

1. Issues > Labels > New label
    - name: `dependencies`; description: `Updates to third-party dependencies and package versions`

## Enable Dependabot
1. Create a `.github/dependabot.yml`
2. Settings > Advanced Security > Enable:
    - Dependency graph
    - Dependabot alerts
    - Dependabot version updates

## Create rulesets
Requires GitHub Team organization account.
1. Settings > Rules > Rulesets > New Ruleset > New branch ruleset

For dev:
```md
Ruleset Name: `dev`
Enforcement status: `Active`
Target branches > Add Target > Include by pattern > `dev`
Branch Rules:
    Restrict deletions: `TRUE`
    Require a pull request before merging: `TRUE`
        Required approvals: `1`
        Require approval fo the most recent reviewable push: `TRUE`
        Require converesation resolution before merging: `TRUE`
        Allowed merge methods: `Merge`, `Squash`
    Block force pushes: `TRUE`
```

For main:
```md
Ruleset Name: `main`
Enforcement status: `Active`
Target branches > Add Target > Include by pattern > `main`
Branch Rules:
    Restrict deletions: `TRUE`
    Require a pull request before merging: `TRUE`
        Required approvals: `1`
        Require approval fo the most recent reviewable push: `TRUE`
        Require converesation resolution before merging: `TRUE`
        Allowed merge methods: `Merge`
    Block force pushes: `TRUE`
```

## Allow actions to write packages
Write permissions are required to push the Docker image to GHCR.
1. Settings > Actions> General > Workkflow permissions > `Read and write permissions`
2. Tick `Allow GitHub Actions to create and approve pull requests` (needed for Release Please)

## Branch Prefixes

1. Settings > Rules > Rulesets > New Ruleset > New branch ruleset > Add a metadata restriction

```md
Applies to: Branch name.
Requirement: Must match a given regex pattern.
Matching pattern: ^(main|dev|feat\/.+|fix\/.+|chore\/.+|refactor\/.+|docs\/.+|test\/.+)$
Description: Branch names must adhere to conventional-branch.
```
