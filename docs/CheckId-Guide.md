# CheckID guide

CheckID is a registry of security checks. Each check has a permanent ID, is tied to one control in the Secure Controls Framework (SCF), and through it to many compliance frameworks. CheckID does not read tenants itself. Tools do that, and they use the ID to look up everything else.

<!-- facts:coverage -->
- 1,156 checks: 342 for Microsoft 365, 360 for Azure and 454 for Windows Server
- 1,133 can be checked by a tool, 23 need a person
- 22 compliance frameworks mapped, plus 4 CIS benchmarks as rule catalogs
- 62 older checks are deprecated and name the check that replaces them
<!-- /facts -->

<!-- facts:version -->
Registry schema **3.10.0**, contract **1.1.0**, built from SCF 2026.1.
<!-- /facts -->

## What an ID looks like

`{SERVICE}-{AREA}-{NNN}`

| Part | Meaning | Examples |
|---|---|---|
| Service | The product | `ENTRA`, `CA`, `EXO`, `DEFENDER`, `SPO`, `TEAMS`, `INTUNE`, `PURVIEW`, `AZ`, `WIN` |
| Area | The subject | `ADMIN`, `MFA`, `SHARING`, `NETWORK` |
| Number | Three digits | `001` |

An ID never changes meaning and is never used again. [CHECKID-NAMESPACES.md](CHECKID-NAMESPACES.md) says which prefix a new check gets, and lists the deprecated checks with their replacements.

A tool can add a sub-number when one check covers several settings. M365-Assess reports `DEFENDER-ANTIPHISH-001.1`, `.2` and so on. The registry only knows the ID without the sub-number.

## What a check holds

| Question | Field |
|---|---|
| What is checked? | `name`, `category`, `licensing` |
| Why does it matter? | `rationale` |
| What happens when it fails? | `impact`, `impactRating.severity`, `blastRadius` |
| How do I fix it, and how much work is that? | `remediation`, `effort` |
| Where can I read more? | `references`, `remediation.portal.learnUrl` |
| Which frameworks ask for it? | `frameworks`, `scf` |
| Who wrote the texts? | `contentSource` |

[SCHEMA.md](../SCHEMA.md) describes every field and has a full example.

## Collectors

The `collector` field groups checks by the way a tool gets the data. The names come from M365-Assess, where most of them are one script.

<!-- facts:collectors -->
| Collector | Checks | ID prefixes |
|---|---:|---|
| `AzAssess` | 814 | `WIN`, `AZ` |
| `Entra` | 92 | `ENTRA` |
| `CAEvaluator` | 28 | `CA`, `ENTRA` |
| `SharePoint` | 27 | `SPO` |
| `PowerBI` | 26 | `PBI`, `POWERBI` |
| `Intune` | 26 | `INTUNE` |
| `ExchangeOnline` | 25 | `EXO`, `ENTRA` |
| `EntApp` | 24 | `ENTRA` |
| `Defender` | 20 | `DEFENDER` |
| `Teams` | 20 | `TEAMS` |
| `PowerPlatform` | 19 | `PP` |
| `Compliance` | 10 | `COMPLIANCE`, `PURVIEW` |
| `CriticalExposure` | 9 | `ENTRA`, `INTUNE`, `CA` |
| `Forms` | 6 | `FORMS` |
| `DNS` | 5 | `DNS` |
| `PurviewRetention` | 4 | `PURVIEW` |
| `Backup` | 1 | `BACKUP` |
<!-- /facts -->

`AzAssess` covers Azure subscriptions and Windows Server, the checks that Az-Assess uses. [CONSUMER-GUIDE.md](CONSUMER-GUIDE.md) says how to sign in and read each service, and the [audits](audits) say what to read per product area.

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
| CIS Microsoft Intune for Windows 11 Benchmark v5.0.1 | `cis-intune-win11-v5` | 419 rules | [Rule catalog](BASELINE-CATALOGS.md) |
| CIS Microsoft Intune for Microsoft Defender Antivirus Benchmark v1.0.1 | `cis-intune-defender-av-v1` | 55 rules | [Rule catalog](BASELINE-CATALOGS.md) |
| CIS Microsoft Edge Benchmark v5.0.1 | `cis-edge-v5` | 147 rules | [Rule catalog](BASELINE-CATALOGS.md) |
| CIS Microsoft Office Enterprise Benchmark v2.0.0 | `cis-office-enterprise-v2` | 240 rules | [Rule catalog](BASELINE-CATALOGS.md) |
<!-- /facts -->

**Mapped by SCF** means that the mapping follows from the SCF control. When SCF maps only the parent of a control, the build uses the parent. **Mapped by CheckID** means that someone linked the check to the recommendation directly.

A mapping says that the check gives evidence for a control. It does not say that the control is met. Many controls also need processes, papers and people that no tool can read.

### NIST SP 800-53 baselines

`frameworks.nist-800-53.profiles` lists the baselines that contain the mapped controls: `Low`, `Moderate`, `High` and `Privacy`. Low is part of Moderate, and Moderate is part of High.

Report against a baseline and not against the whole catalog. "31 of 149 controls in the Low baseline have a check" is useful. "31 of 1,189 controls" is not, because most of the catalog is about buildings, staff and procedures.

### Essential Eight

The [Essential Eight](https://www.cyber.gov.au/resources-business-and-government/essential-cyber-security/essential-eight) of the Australian Signals Directorate has eight strategies at three maturity levels. A control ID has the form `ML{level}-P{strategy}`, for example `ML1-P4`.

| Key | Strategy |
|---|---|
| P1 | Application control |
| P2 | Patch applications |
| P3 | Configure Microsoft Office macro settings |
| P4 | User application hardening |
| P5 | Restrict administrative privileges |
| P6 | Patch operating systems |
| P7 | Multi-factor authentication |
| P8 | Regular backups |

### CIS profiles

The Microsoft 365 benchmarks combine a license with a level: `E3-L1`, `E3-L2`, `E5-L1` and `E5-L2`. Level 1 is part of level 2, and E3 is part of E5. The Intune, Edge and Office benchmarks have hundreds of rules each, so they are [rule catalogs](BASELINE-CATALOGS.md) and not single checks.

## Result values

CheckID holds no results. M365-Assess uses these, and other tools can do the same:

| Status | Meaning |
|---|---|
| `Pass` | The setting is right |
| `Fail` | The setting is wrong |
| `Warning` | Not wrong, but weaker than advised |
| `Review` | A person has to decide |
| `Info` | A fact without right or wrong. Not part of a score |
| `Skipped` | Not evaluated, for example because a license or permission is missing |

Never count data that could not be read as an empty tenant. [CONSUMER-GUIDE.md](CONSUMER-GUIDE.md) explains the difference.

## Adding a check

1. Look for an existing check of the same setting. One setting has one current check.
2. Choose the prefix from [CHECKID-NAMESPACES.md](CHECKID-NAMESPACES.md) and the next free number.
3. Add the check to the source file:
   - Microsoft 365: `data/scf-check-mapping.json`, with `scfPrimary`, `licensing`, `impactSeverity`, `remediation` and the benchmark IDs.
   - Azure and Windows: `data/az-assess-source-checks.json`.
4. Write `rationale`, `impact` and at least two `references`, and set `contentSource`. [authoring-guide.md](authoring-guide.md) says how.
5. For a portal path, follow [ADR 0002](adr/0002-portal-path-vocabulary.md) and the steps in [SCHEMA-MIGRATION-3.x.md](SCHEMA-MIGRATION-3.x.md#when-you-add-or-change-a-portal-path).
6. Build and test:

   ```powershell
   python scripts/Build-Registry.py
   python scripts/check_contract_bump.py base.json data/registry.json --write   # base.json is the registry on main
   python scripts/Build-DocFacts.py
   ./scripts/Test-RegistryData.ps1
   Invoke-Pester ./tests/
   python -m pytest tests
   ```

7. Look at the mappings that the build derived. If SCF misses one or adds a wrong one, put it in `frameworkOverrides` on the check, with a `reason`.

## Correcting a mapping or an effort value

Corrections are part of the check in `data/scf-check-mapping.json`:

- `frameworkOverrides` adds to or replaces the controls that SCF gives. The registry then shows `source: "manual-override"`.
- `effortOverride` replaces calculated effort values. Its `rationale` becomes `effort.overrideReason`.

The separate files `framework-overrides.json` and `effort-overrides.json` are gone since v3.0.0.
