# tools/

Consumer-side scripts that don't ship as part of the registry build pipeline. Each is run on the consumer's machine against their own data — output stays local and is gitignored where applicable.

## `import-cis-prose.py`

**Purpose.** Imports CIS-authored prose (Description, Rationale Statement, Impact Statement, Remediation Procedure, Audit Procedure, Additional Information) from your licensed copy of any CIS Benchmark spreadsheet into a gitignored local artifact, `data/<framework-key>-authored.local.json`. Once present, `scripts/Build-Registry.py` merges the prose into the `frameworks.<framework-key>.cisAuthored` block of every check mapped to that benchmark.

**Why it's here, not in `scripts/`.** The CIS SecureSuite membership agreement permits members to use CIS Benchmark content for internal use within the member organization but does not permit public redistribution. CheckID respects this constraint: the public repository ships the *structure* (the `cisAuthored` schema block) and the *importer*, but never the prose itself. Each consumer populates their local artifact from their own licensed copy. See [`LICENSES/CIS-CONSUMER-SIDE.md`](../LICENSES/CIS-CONSUMER-SIDE.md) for the full posture.

**Prerequisites.**

- A licensed copy of the benchmark spreadsheet (CIS SecureSuite membership grants this)
- Python 3.11+ with `openpyxl` (`pip install openpyxl`)

**Which benchmark.** The framework key comes from the spreadsheet's file name, so keep the name CIS gives it. The major version ends the key.

| Spreadsheet | Framework key |
|---|---|
| `CIS_Microsoft_365_Foundations_Benchmark_v7.0.0.xlsx` | `cis-m365-v7` |
| `CIS_Microsoft_365_Foundations_Benchmark_v6.0.1.xlsx` | `cis-m365-v6` |
| `CIS_Microsoft_Dynamics_365_Power_Platform_v1.0.1.xlsx` | `cis-power-platform-v1` |
| `CIS_Microsoft_Intune_for_Windows_11_Benchmark_v5.0.1.xlsx` | `cis-intune-win11-v5` |
| `CIS_Microsoft_Intune_for_Microsoft_Defender_Antivirus_Benchmark_v1.0.1.xlsx` | `cis-intune-defender-av-v1` |
| `CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx` | `cis-edge-v5` |
| `CIS_Microsoft_Office_Enterprise_Benchmark_v2.0.0.xlsx` | `cis-office-enterprise-v2` |
| `CIS_Microsoft_Windows_Server_2025_Benchmark_v2.0.0.xlsx` | `cis-windows-server-2025-v2` |

Any other CIS benchmark gets a key built from its name. When a folder holds two releases of the same major version, the newer one is used. `Certification` spreadsheets are skipped.

**Default location.** `../SecFrame/CIS/`. Override with `--cis-dir`, or name one spreadsheet with `--file`.

**Usage.**

```bash
# Every benchmark found in the default folder
python tools/import-cis-prose.py

# See what a folder holds, then import one benchmark from it
python tools/import-cis-prose.py --cis-dir /path/to/cis-files --list
python tools/import-cis-prose.py --cis-dir /path/to/cis-files --benchmark cis-m365-v7

# One spreadsheet by path
python tools/import-cis-prose.py --file /path/to/CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx

# Subset of fields (e.g., audit procedure only for verifier UX)
python tools/import-cis-prose.py --include audit

# Then rebuild the registry to merge the prose into your local registry
python scripts/Build-Registry.py
```

**Output.** One `data/<framework-key>-authored.local.json` per benchmark, all gitignored. Each contains a `_warning` field reminding consumers not to commit or redistribute.

**Build-Registry consumption.** When at least one local artifact is present, `scripts/Build-Registry.py` writes **two** files:
- `data/registry.json` — canonical, NEVER contains CIS-authored prose (always safe to commit)
- `data/registry.local.json` — prose-enriched variant, gitignored

Downstream consumers (M365-Assess etc.) load `registry.local.json` if it exists, falling back to `registry.json` otherwise. The output-separation architecture means a `git status` after a local rebuild never accidentally surfaces prose in committable diffs. See [`LICENSES/CIS-CONSUMER-SIDE.md`](../LICENSES/CIS-CONSUMER-SIDE.md) for the full posture.

**Field semantics.** All six fields are CIS-authored prose, distinct from CheckID's check-level authored content:

| Local field | CIS column | Distinct from CheckID's... |
|---|---|---|
| `description` | Description | (no CheckID equivalent — CheckID has `name` only) |
| `rationale` | Rationale Statement | check-level `rationale` (CheckID-authored, paraphrased) |
| `impact` | Impact Statement | check-level `impact` (CheckID-authored) |
| `remediation` | Remediation Procedure | check-level `remediation` (structured, channel-typed) |
| `audit` | Audit Procedure | `hasAutomatedCheck` (CheckID's automation status) |
| `additionalInfo` | Additional Information | (no CheckID equivalent) |

**Downstream consumers (M365-Assess, etc.).** When CheckID's local registry build includes `cisAuthored` blocks, downstream consumers can render side-by-side panels: CheckID-authored narrative for the practitioner audience + CIS-authored verbatim text for compliance evidence. The two streams stay distinct so consumers can label each appropriately.

**Re-running.** Re-run the importer after each CIS Benchmark version bump or whenever you've updated your licensed XLSX. The output is fully regenerated each run.

---

## `migrate-checkid-3.0.ps1`

PowerShell port of the v2.x → v3.0 registry migration parser. Converts a v2.x registry to v3.0 shape locally for consumer testing without depending on Python tooling. See [`docs/SCHEMA-MIGRATION-3.0.md`](../docs/SCHEMA-MIGRATION-3.0.md).
