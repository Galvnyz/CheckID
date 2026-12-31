# Contracts between CheckID and its consumers

Several tools read `data/registry.json`. This page says what they can rely on, what counts as a breaking change, and what happens in each repository when one comes.

<!-- facts:version -->
Registry schema **3.10.0**, contract **1.1.0**, built from SCF 2026.1.
<!-- /facts -->

## What the contract is

The contract is the shape and the content of `data/registry.json`: which checks exist, which frameworks they map to, which fields they have, and which values those fields can hold.

These are not part of it:

- The cmdlets of the PowerShell module. The release version covers them. See [VERSIONING.md](../VERSIONING.md).
- The reference data and rule catalogs. Each file has its own schema.
- The order of the checks, and the `dataVersion` date.

## Contract version

`contractVersion` in `registry.json` has the form `MAJOR.MINOR.PATCH`.

| Bump | Meaning | What a consumer does |
|---|---|---|
| **Major** | Something was removed | Changes its code or maps, then moves its pin |
| **Minor** | Something was added | Nothing, unless it wants to use the new part |
| **Patch** | A value or a text changed | Nothing |

One pull request makes one bump, the largest that any of its changes needs. The version only goes up. Registries of releases 3.0.0 to 3.9.0 have no `contractVersion` and count as `1.0.0`.

## Breaking changes (major)

| Change | Why it breaks |
|---|---|
| A check is removed | Results and maps point to an ID that no longer exists |
| A framework mapping is removed from a check | A compliance report loses evidence |
| A field stops being required | Code that reads it without a test fails |
| A field is removed from the schema | The same, for optional fields |
| An allowed value is removed | A filter on that value finds nothing |

A renamed check, field or value is a removal and an addition, so it is breaking.

To replace a check without a break, keep the old one and give it `deprecatedFor`. That is a minor change. Remove it in the next major version.

## Other changes

| Bump | Change |
|---|---|
| **Minor** | A check, a framework mapping, a field or an allowed value is added |
| **Patch** | The text or value of an existing field changes, such as a title, a remediation step, a severity or the control IDs of a mapping |

An optional field can disappear from a single check in a patch, because a consumer has to expect that anyway.

A patch can still change what a report says. If a severity or a control ID changes, name it in the changelog.

## How CheckID finds a mismatch

`.github/workflows/contract-bump-check.yml` runs on each pull request that changes the registry or its schema.

1. It compares both files with the ones on `main`, with `scripts/check_contract_bump.py`.
2. It writes a comment with each change and the bump that it needs.
3. It fails if `contractVersion` has not moved far enough, or went down.

To set the right version:

```bash
git show origin/main:data/registry.json > base.json
git show origin/main:data/registry.schema.json > base.schema.json
python scripts/check_contract_bump.py base.json data/registry.json \
  --base-schema base.schema.json --head-schema data/registry.schema.json --write
```

`Build-Registry.py` keeps the version that is in the registry, so a rebuild does not undo it.

## How a consumer pins and gates

A consumer has a file `.github/checkid-contract.yml` that names the major version it was written for:

```yaml
pinnedMajor: 1
registryPath: controls/registry.json
```

A workflow there calls `consumer-contract-gate.yml` from this repository. It fails when the registry has another major version, so a sync pull request with a breaking registry cannot pass unnoticed. [contract-gate.md](consumer-guide/contract-gate.md) has the steps and all settings.

## How consumers are told

When a merge to `main` raises the major part, `dispatch-contract-bump.yml` sends the event `checkid-contract-bump` to each repository in [`.github/cross-repo-consumers.yml`](../.github/cross-repo-consumers.yml) that has `dispatch: true`.

| Field of the event | Content |
|---|---|
| `prevContractVersion`, `newContractVersion` | The version before and after |
| `prevSha`, `newSha` | The commits in CheckID |
| `pullRequest` | Link to the CheckID pull request |
| `breakingChanges`, `breakingChangeCount` | The first 20 breaking changes, and the number of all |
| `migrationGuide` | Link to this page |

Two things are needed for this: the GitHub App of the maintainer is installed on the consumer ([REFERENCES.md](../REFERENCES.md#secrets)), and the consumer has a workflow for the event. Minor and patch bumps send nothing.

A consumer without the event is still safe. Its gate stops the new registry.

## The migration issue

The workflow in the consumer calls `receive-contract-bump.yml` from this repository. It opens one issue for each new major version, with the number of changes and a checklist. A comment lists every change by check: what changed, what to do, and the [audit page](audits) that talks about the check.

A second run for the same version updates the comment and opens no second issue. [contract-gate.md](consumer-guide/contract-gate.md#open-a-migration-issue-automatically) has the workflow to copy.

## Changing the contract on purpose

1. Ask whether it can be done without a break: add the new part, mark the old one with `deprecatedFor` or in the docs, and remove it later.
2. Collect removals for one major version instead of several.
3. Describe the change and what a consumer has to do in [SCHEMA-MIGRATION-3.x.md](SCHEMA-MIGRATION-3.x.md).
4. Set the version with `--write`, as above.
5. Merge. The consumers get their issue, and move their pin when they are ready.
