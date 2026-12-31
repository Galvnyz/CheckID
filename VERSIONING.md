# Versioning

Other projects depend on CheckID. This page says what each version means and how to pin one.

<!-- facts:version -->
Registry schema **3.10.0**, contract **1.1.0**, built from SCF 2026.1.
<!-- /facts -->

## The versions

| Version | Where | Moves when |
|---|---|---|
| **Release** | `ModuleVersion` in `CheckID.psd1`, `schemaVersion` in `registry.json`, and the git tag. All three are always equal, and CI checks it | The module or the registry changes in a release |
| **Contract** | `contractVersion` in `registry.json` | The shape or content that consumers rely on changes. CI works out how far it has to move |
| **Data** | `dataVersion` in `registry.json` (a date) | Every build. For information only, never pin to it |

The release version covers the whole package, with the cmdlets. The contract version covers only the registry, and answers one question: can my tool still read this? A tool can move from release 3.8 to 3.9 without looking when the contract version keeps its major part.

## Release version

| Bump | When |
|---|---|
| **Major** | A cmdlet or a registry field is removed or renamed, a parameter changes, or an existing field gets another meaning |
| **Minor** | New cmdlets, optional parameters, fields, checks or mappings |
| **Patch** | Fixes that change no shape: corrected titles, texts or bugs |

## Contract version

| Bump | When |
|---|---|
| **Major** | Something a consumer relies on is gone: a check, a framework mapping, a required field, a schema field or an allowed value |
| **Minor** | Something was added |
| **Patch** | A value or a text changed |

[CROSS-REPO-CONTRACTS.md](docs/CROSS-REPO-CONTRACTS.md) has the full rules, and says what happens in the consumer repositories after a major bump. Releases 3.0.0 to 3.9.0 have no `contractVersion` and count as contract 1.0.0.

## How to pin

- **You copy `registry.json` from a release:** use a tag, never `main`, and add the [contract gate](docs/consumer-guide/contract-gate.md) to your CI.
- **You use a submodule:** point it at a tag, and add the same gate.
- **You use the PowerShell module:** stay in one major version.

<!-- facts:pin -->
```powershell
RequiredModules = @(@{ ModuleName = 'CheckID'; ModuleVersion = '3.10.0'; MaximumVersion = '3.999.999' })
```
<!-- /facts -->

- **You use the Python or JSON file directly:** compare the major part of `contractVersion` when your tool starts, and stop with a clear message when it is another one.

## Consumers

| Consumer | How it uses CheckID |
|---|---|
| [M365-Assess](https://github.com/Galvnyz/M365-Assess) | Copies the registry, the frameworks and the reference data from a release |
| Az-Assess | Reads the Azure and Windows checks |
| EZ-CMMC | Reads the CMMC mappings and `data/cmmc-ez-handoff.json` |
| M365-Remediate | Submodule |
| StrykerScan | Maps its own check IDs to CheckID |

[`.github/cross-repo-consumers.yml`](.github/cross-repo-consumers.yml) is the list that the workflows use.

## What v4.0.0 will remove

The [v4.0.0 milestone](https://github.com/Galvnyz/CheckID/milestone/45) collects the breaking changes, so that consumers migrate once:

- The `ConvertTo-LegacyRemediationString` cmdlet and `tools/migrate-checkid-3.0.ps1` ([#295](https://github.com/Galvnyz/CheckID/issues/295)). Read the `remediation` object instead.
- The deprecated checks. Follow `deprecatedFor` to the current check. [CHECKID-NAMESPACES.md](docs/CHECKID-NAMESPACES.md) lists every pair.
- The older fields in `role-tiers.json` and `microsoft-first-party-appids.json`. Read `entries` instead. See [REFERENCE-DATA.md](docs/REFERENCE-DATA.md).

It comes out when the consumers above have moved off these. No date is set.

## History

Until v2.22.0 the git tags ran ahead of the other versions: tag v2.21.0 had `ModuleVersion` 2.6.0 and `schemaVersion` 2.2.0. Since v2.22.0 all three are equal.
