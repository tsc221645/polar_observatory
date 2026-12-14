# Repository governance

This document records the GitHub settings required to enforce `CONTRIBUTING.md`. Repository files can describe and review the policy, but branch protection must be enabled by a repository administrator in GitHub settings or through the GitHub API.

## `main` branch rules

Configure a branch protection rule or ruleset for `main` with:

- require a pull request before merging;
- require at least one approving review;
- dismiss stale approvals when new commits are pushed;
- require approval from Code Owners;
- require all review conversations to be resolved;
- require the branch to be up to date before merging;
- require successful required status checks before merging;
- require signed commits if the maintainer team can support verified signing;
- block force pushes and branch deletion;
- restrict direct pushes to maintainers or an explicitly named release role;
- allow administrator bypass only for documented emergency recovery, followed by a corrective issue.

## Required checks

As CI is introduced, mark the stable aggregate check as required rather than requiring path-specific checks that may not run on every pull request. Initial checks should cover Go formatting, tests, vet and race tests, OpenAPI validation, migration validation, secret/dependency scanning, and fixture-based integration tests.

Do not require a check name until it exists consistently on pull requests. Revisit this document whenever workflow names or repository ownership change.

## Approval policy

One approval is the minimum for ordinary changes. Require two approvals for release tags, production deployment configuration, security policy changes, destructive migrations, or changes to scientific methodology once the project has enough active maintainers.
