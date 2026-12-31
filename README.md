# CheckID

<!-- facts:badges -->
[![Checks](https://img.shields.io/badge/checks-1156-blue)](https://github.com/Galvnyz/CheckID/blob/main/data/registry.json)
[![Frameworks](https://img.shields.io/badge/frameworks-22-blue)](https://github.com/Galvnyz/CheckID/blob/main/SCHEMA.md#supported-frameworks)
<!-- /facts -->
[![Release](https://img.shields.io/github/v/release/Galvnyz/CheckID)](https://github.com/Galvnyz/CheckID/releases/latest)

Stable, unique identifiers for security configuration checks, mapped across compliance frameworks through the [Secure Controls Framework (SCF)](https://securecontrolsframework.com/).

## What is CheckID?

CheckID gives every security check a permanent ID and maps it to controls in many compliance frameworks at once. Instead of tracking "CIS 1.1.3" in one report and "AC-6(5)" in another, you use `ENTRA-ADMIN-001` and get both, plus ISO 27001, HIPAA, SOC 2, FedRAMP and more.

CheckID is the upstream registry. Tools such as [M365-Assess](https://github.com/Galvnyz/M365-Assess), Az-Assess, EZ-CMMC, M365-Remediate and StrykerScan read it, and each tool collects its own data from a tenant.

**Where the mappings come from:** every check is tied to an SCF control. SCF maps that control to the other frameworks. CheckID adds the mappings that SCF does not have, such as the CIS Microsoft 365 benchmarks.

**Format:** `{SERVICE}-{AREA}-{NNN}`, for example `ENTRA-ADMIN-001` or `DEFENDER-SAFELINKS-001`.

**What is in it now:**

<!-- facts:coverage -->
- 1,156 checks: 342 for Microsoft 365, 360 for Azure and 454 for Windows Server
- 1,133 can be checked by a tool, 23 need a person
- 22 compliance frameworks mapped, plus 4 CIS benchmarks as rule catalogs
- 62 older checks are deprecated and name the check that replaces them
<!-- /facts -->

<!-- facts:version -->
Registry schema **3.10.0**, contract **1.1.0**, built from SCF 2026.1.
<!-- /facts -->

The Azure and Windows checks come from five CIS benchmarks: Azure Foundations v5.0.0, Azure Compute Services v2.0.0, Azure Database Services v2.0.0, Azure Kubernetes Service v1.8.0 and Windows Server 2025 v2.0.0.

## Quick start

Add CheckID to your repository as a submodule, or clone it:

```bash
git submodule add https://github.com/Galvnyz/CheckID.git lib/CheckID
```

```powershell
Import-Module ./lib/CheckID/CheckID.psd1

# All current checks, without the deprecated ones
$checks = Get-CheckRegistry -ExcludeDeprecated

# One check
$check = Get-CheckById 'ENTRA-ADMIN-001'
$check.name          # "Ensure that between two and four global admins are designated"
$check.rationale     # why the control exists
$check.impact        # what happens when the check fails
$check.frameworks    # every framework mapping, with titles

# Search by framework, control ID or keyword
Search-Check -Framework 'hipaa' -Keyword 'password'
Search-Check -ControlId 'AC-6'

# SCF details
Get-ScfControl 'ENTRA-ADMIN-001'
Search-CheckByScf -Domain 'Endpoint Security'
```

`data/registry.json` is a plain JSON file, so any language can read it:

```python
import json

with open('lib/CheckID/data/registry.json', encoding='utf-8') as f:
    registry = json.load(f)

for check in registry['checks']:
    if 'hipaa' in check['frameworks'] and 'deprecatedFor' not in check:
        print(f"{check['checkId']}: {check['frameworks']['hipaa']['controlId']}")
```

A tool can also copy the registry from a release in CI. [REFERENCES.md](REFERENCES.md#how-a-consumer-gets-the-registry) compares the ways.

To write a spreadsheet with one column per framework:

```powershell
./lib/CheckID/scripts/Export-ComplianceMatrix.ps1 -AssessmentFolder ./output
```

## Supported frameworks

<!-- facts:frameworks -->
| Framework | Key | Coverage | Mapped by |
|---|---|---|---|
| CIS Microsoft 365 Foundations Benchmark v7.0.0 | `cis-m365-v7` | 187 checks | CheckID |
| NIST SP 800-53 Rev 5 | `nist-800-53` | 1,123 checks | SCF (framework 46) |
| NIST Cybersecurity Framework 2.0 | `nist-csf` | 875 checks | SCF (framework 70) |
| ISO/IEC 27001:2022 Annex A (reference controls) | `iso-27001` | 1,067 checks | SCF (framework 28, 29) |
| DISA STIG: Microsoft Entra ID | `stig` | 10 checks | CheckID |
| PCI DSS v4.0.1 | `pci-dss` | 1,104 checks | SCF (framework 73) |
| CMMC 2.0 | `cmmc` | 1,129 checks | SCF (framework 99, 100, 101, 102) |
| HIPAA | `hipaa` | 539 checks | SCF (framework 124, 125) |
| CISA Secure Cloud Business Applications (SCuBA) | `cisa-scuba` | 94 checks | CheckID |
| SOC 2 Trust Services Criteria | `soc2` | 1,154 checks | SCF (framework 2) |
| ASD Essential Eight | `essential-eight` | 661 checks | SCF (framework 210) |
| CIS Controls v8.1 | `cis-controls-v8` | 1,072 checks | SCF (framework 5) |
| FedRAMP Rev 5 | `fedramp` | 1,123 checks | SCF (framework 114, 115, 116, 117) |
| MITRE ATT&CK | `mitre-attack` | 942 checks | SCF (framework 37) |
| EU GDPR | `gdpr` | 14 checks | SCF (framework 164) |
| ISO/IEC 27017:2015 | `iso-27017` | 1,059 checks | SCF (framework 30) |
| NIST SP 800-171 Rev. 2 | `nist-800-171` | 1,130 checks | SCF (framework 63) |
| EU NIS2 | `nis2` | 326 checks | SCF (framework 165) |
| EIDSCA | `eidsca` | 21 checks | CheckID |
| ISO/IEC 27002:2022 | `iso-27002` | 1,067 checks | SCF (framework 28, 29) |
| CIS Microsoft 365 Foundations Benchmark v6.0.1 | `cis-m365-v6` | 167 checks | CheckID |
| CIS Microsoft Dynamics 365 Power Platform Benchmark v1.0.1 | `cis-power-platform-v1` | 19 checks | CheckID |
| CIS Microsoft Intune for Windows 11 Benchmark v5.0.1 | `cis-intune-win11-v5` | 419 rules | [Rule catalog](docs/BASELINE-CATALOGS.md) |
| CIS Microsoft Intune for Microsoft Defender Antivirus Benchmark v1.0.1 | `cis-intune-defender-av-v1` | 55 rules | [Rule catalog](docs/BASELINE-CATALOGS.md) |
| CIS Microsoft Edge Benchmark v5.0.1 | `cis-edge-v5` | 147 rules | [Rule catalog](docs/BASELINE-CATALOGS.md) |
| CIS Microsoft Office Enterprise Benchmark v2.0.0 | `cis-office-enterprise-v2` | 240 rules | [Rule catalog](docs/BASELINE-CATALOGS.md) |
<!-- /facts -->

[docs/CheckId-Guide.md](docs/CheckId-Guide.md) explains the NIST baselines, the Essential Eight levels and the CIS profiles.

## Documentation

| Page | What it answers |
|---|---|
| [CheckId-Guide.md](docs/CheckId-Guide.md) | How the system works, and how to add a check |
| [SCHEMA.md](SCHEMA.md) | What every field in `registry.json` means |
| [VERSIONING.md](VERSIONING.md) | How versions work and how to pin one |
| [CROSS-REPO-CONTRACTS.md](docs/CROSS-REPO-CONTRACTS.md) | What counts as a breaking change, and how consumers are protected from one |
| [contract-gate.md](docs/consumer-guide/contract-gate.md) | How to stop your tool from taking a registry it was not written for |
| [CONSUMER-GUIDE.md](docs/CONSUMER-GUIDE.md) | How to read a tenant: sign-in, limits, paging and errors for five services |
| [docs/audits](docs/audits) | Per product area: what to check, how to read it and what the results mean |
| [REFERENCE-DATA.md](docs/REFERENCE-DATA.md) | Shared lists for collectors: role tiers, Microsoft apps, licensed features and more |
| [BASELINE-CATALOGS.md](docs/BASELINE-CATALOGS.md) | The rule catalogs for Intune, Edge and Office |
| [CHECKID-NAMESPACES.md](docs/CHECKID-NAMESPACES.md) | Which prefix a new check gets, and which checks are deprecated |
| [authoring-guide.md](docs/authoring-guide.md) | How to write a rationale and an impact |
| [data-quality-guarantees.md](docs/data-quality-guarantees.md) | What CI enforces, and what you can rely on |
| [SCHEMA-MIGRATION-3.0.md](docs/SCHEMA-MIGRATION-3.0.md), [3.x](docs/SCHEMA-MIGRATION-3.x.md) | What changed for consumers |
| [architecture.md](docs/architecture.md) | Diagrams of the build and the release flow |
| [docs/adr](docs/adr) | Decisions that later changes have to respect |

## CIS benchmark text

CheckID holds the numbers, titles and profiles of CIS recommendations, not the text that CIS wrote about them. A CIS SecureSuite member can add that text to a local copy with `tools/import-cis-prose.py`. [LICENSES/CIS-CONSUMER-SIDE.md](LICENSES/CIS-CONSUMER-SIDE.md) explains why it works this way.

## Repository structure

```
data/
  registry.json                  the registry (built, do not edit)
  registry.schema.json           its JSON Schema
  scf-check-mapping.json         source of the Microsoft 365 checks
  az-assess-source-checks.json   source of the Azure and Windows checks
  scf-framework-map.json         which SCF frameworks are included
  framework-titles.json          titles of the framework controls
  frameworks/                    one file per framework
  baselines/                     rule catalogs for Intune, Edge and Office
candidates/                      new Azure checks that wait for review
scripts/                         build, validation and reports
tools/                           import of CIS text, migration from 2.x
tests/                           Pester and pytest tests
docs/                            documentation
```

## Building the registry

The build needs `scf.db` from the private SecFrame repository.

```powershell
python scripts/Build-Registry.py          # writes data/registry.json
python scripts/Build-DocFacts.py          # updates the numbers and tables in the docs
./scripts/Test-RegistryData.ps1           # data quality checks
Invoke-Pester ./tests/                    # PowerShell tests
python -m pytest tests                    # Python tests
```

New Azure checks go through a review step. `scripts/Build-CisAzureCandidates.py` reads the CIS spreadsheets in SecFrame and writes `candidates/az-candidates.json`. A person moves the good ones to `data/az-assess-source-checks.json`. See [candidates/README.md](candidates/README.md).

## Contributing

1. Create a branch.
2. Edit `data/scf-check-mapping.json` (Microsoft 365) or `data/az-assess-source-checks.json` (Azure and Windows). [CheckId-Guide.md](docs/CheckId-Guide.md#adding-a-check) has the steps.
3. Build the registry and run the tests, as above.
4. Open a pull request. CI says whether the contract version has to move.

Help is welcome with checks for other platforms, more frameworks (SCF maps over 200), and client libraries for other languages.

## License

[MIT](LICENSE)
