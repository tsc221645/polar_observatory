# Contributing to Polar Observatory

Polar Observatory is scientific software. Contributions must preserve reproducibility, provenance, and the distinction between code and source-data rights.

## Before opening a change

- Open an issue for new features, scientific-method changes, schema changes, or data-source integrations unless the change is a small documentation or maintenance fix.
- Do not commit credentials, downloaded datasets, database dumps, raw source files, or generated runtime data. Use synthetic fixtures or explicitly approved samples.
- Check `DATA_LICENSES.md` before adding or redistributing source-derived material.

## Branches and commits

Work from an up-to-date `main` branch and use a short topic branch such as `feat/observations-api`, `fix/cursor-pagination`, or `docs/contributing-guide`.

Use Conventional Commits:

```text
<type>(<scope>): <imperative summary>
```

Supported types are `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`, and `revert`. Keep commits focused and explain scientific or schema changes in the body when needed.

Do not commit directly to `main` or rewrite shared branch history.

## Pull requests

Every change to `main` must go through a pull request. Describe the problem, proposed change, API/schema/scientific/license/security impact, tests, and documentation updates. Keep unrelated refactors out of the change and include source URL, version, terms review, checksum, or fixture provenance for source-data changes.

At least one approving review is required. Changes to scientific methodology, data licensing, migrations, or security require CODEOWNER review when assigned. Authors must resolve review conversations before merge.

## Required checks

For the Go API, run:

```sh
cd services/api
gofmt -w ./cmd ./internal
go test ./...
go vet ./...
```

Also run `git diff --check`. CI is authoritative when it is stricter than local instructions.

## Scientific and data standards

Preserve original values, units, flags, checksums, and lineage. Do not replace missing values with zero, silently alter source data, or present an estimate as a direct observation. Changes to formulas, baselines, regions, quality rules, or revisions require a documented method version and deterministic fixture tests.

## License and third-party material

The repository code license is pending explicit project-owner selection. Source datasets and provider terms are separate from the software license; consult `DATA_LICENSES.md` and do not infer redistribution rights from the eventual code license.
