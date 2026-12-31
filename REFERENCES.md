# References

Where the data comes from, who uses it, and how it moves between the repositories.

## Sources

### SecFrame

[SecFrame](https://github.com/Galvnyz/SecFrame) is a private library of framework documents. The build reads one file from it:

| File | What it gives |
|---|---|
| `SCF/scf.db` | The Secure Controls Framework 2026.1 as a SQLite database: controls, assessment objectives, risks, threats and the mappings to other frameworks |

`SCF/Build-ScfDatabase.py` in SecFrame builds it from the spreadsheet that [SCF](https://securecontrolsframework.com/) publishes. The file is not committed there, so a build needs it locally.

### Files in this repository

| File | What it gives |
|---|---|
| `data/scf-check-mapping.json` | The Microsoft 365 checks: SCF controls, texts, remediation, benchmark IDs and corrections |
| `data/az-assess-source-checks.json` | The Azure and Windows checks |
| `data/scf-framework-map.json` | Which SCF frameworks are included, and under which key |
| `data/framework-titles.json` | Titles of the framework controls |
| `data/cis-*-crosswalk.json` | Number, title and profile of the CIS recommendations |
| `data/eidsca-crosswalk.json`, `data/scuba-nist-mapping.json` | EIDSCA tests and CISA SCuBA policies |

### CIS benchmarks

CheckID uses the numbers, titles and profiles of CIS recommendations. The text that CIS wrote is licensed and stays out of this repository. [LICENSES/CIS-CONSUMER-SIDE.md](LICENSES/CIS-CONSUMER-SIDE.md) says how a CIS member adds it to a local copy.

### Audits

The pages in [docs/audits](docs/audits) are research per product area: what an attacker does, which settings matter, how to read them and what a result means. They are the source for new checks and for collectors.

## Consumers

| Project | How it gets CheckID | How it is updated |
|---|---|---|
| [M365-Assess](https://github.com/Galvnyz/M365-Assess) | Copies the registry, frameworks, rule catalogs and reference data into `controls/` | `sync-checkid.yml` opens a pull request for each release |
| Az-Assess | Reads the Azure and Windows checks | By hand |
| EZ-CMMC | Reads the CMMC mappings and `data/cmmc-ez-handoff.json` | `checkid-released` event |
| M365-Remediate | Submodule `lib/CheckID` | `sync-checkid.yml` opens a pull request for each release |
| StrykerScan | `checks/checkid-mapping.json` maps its own IDs to CheckID | By hand. It does not read the registry when it runs |

### How a consumer gets the registry

| Way | Good for | What to do |
|---|---|---|
| Copy from a release | Tools that ship the registry, such as M365-Assess | A workflow downloads `data/` from a release tag and opens a pull request |
| Submodule | Applications that need the module or several files | `git submodule add https://github.com/Galvnyz/CheckID.git lib/CheckID`, then check out a tag |
| Map | Scanners with their own IDs | A file that maps each local ID to a CheckID |

Take a release tag and not `main`, and add the [contract gate](docs/consumer-guide/contract-gate.md).

## Reference data

Some lists are needed by several tools. They live here once, so the copies cannot drift apart. [REFERENCE-DATA.md](docs/REFERENCE-DATA.md) describes each file.

| File | Content |
|---|---|
| `data/role-tiers.json` | Microsoft Entra roles by tier |
| `data/tier0-permissions.json` | Graph application permissions that can lead to Global Administrator |
| `data/microsoft-first-party-appids.json` | IDs of Microsoft's own apps |
| `data/mitre-technique-map.json` | Tactic of each ATT&CK technique |
| `data/transport-rule-actions.json` | How serious each mail flow rule action is |
| `data/power-platform-connectors.json` | Power Platform connectors that can move data out |
| `data/sku-feature-map.json` | Paid Microsoft 365 features and the plans that include them |
| `data/baselines/` | Rule catalogs for the CIS Intune, Edge and Office benchmarks. See [BASELINE-CATALOGS.md](docs/BASELINE-CATALOGS.md) |

Each file has a JSON Schema next to it and tests in `tests/`.

## How changes travel

| Event | From | To | Workflow |
|---|---|---|---|
| `secframe-updated` | SecFrame, on a merge to `main` | CheckID | `rebuild-from-secframe.yml` rebuilds and opens a pull request |
| `checkid-released` | CheckID, on a release tag | Consumers | `notify-downstream.yml`, then the sync workflow of the consumer |
| `checkid-preview` | CheckID, on a merge to `main` | Consumers that want it. M365-Assess does not | `notify-downstream-preview.yml` |
| `checkid-contract-bump` | CheckID, on a breaking change | Consumers | `dispatch-contract-bump.yml`, then `receive-contract-bump.yml` |

[architecture.md](docs/architecture.md#release) has a diagram, and [CROSS-REPO-CONTRACTS.md](docs/CROSS-REPO-CONTRACTS.md) describes the last event.

## Secrets

The workflows that send events to other repositories get a short-lived token from a GitHub App, with `actions/create-github-app-token`. Set this up in CheckID under **Settings > Secrets and variables > Actions**:

| Kind | Name | Value |
|---|---|---|
| Variable | `DISPATCH_APP_ID` | The Client ID of the app, or its numeric App ID |
| Secret | `DISPATCH_APP_PRIVATE_KEY` | The full content of the `.pem` file |

The app needs the repository permissions **Contents: Read and write** and **Pull requests: Read and write**. Install it on CheckID, SecFrame, M365-Assess, M365-Remediate, StrykerScan and EZ-CMMC. For most events, one missing repository stops the job for all of them.

SecFrame still uses a personal access token, `CROSS_REPO_TOKEN`, in `notify-checkid*.yml` until it moves to the same app.
