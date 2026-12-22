# Baseline rule catalogs

`data/baselines/<framework-key>.json` holds one rule per recommendation of a device configuration benchmark. A consumer uses it to compare a tenant's Intune policies with the benchmark, one recommendation at a time.

| Catalog | Benchmark | Rules | Profiles |
|---|---|---|---|
| `cis-intune-win11-v5` | CIS Microsoft Intune for Windows 11 v5.0.1 | 419 | L1 307, L2 83, BL 29 |
| `cis-intune-defender-av-v1` | CIS Microsoft Intune for Microsoft Defender Antivirus v1.0.1 | 55 | L1 52, L2 3 |

The rules are not registry checks. 474 extra checks would drown the tenant-level ones in every framework view. Instead, the registry has one roll-up check per benchmark and profile (`INTUNE-BASELINE-001` to `-005`), and its `baseline` field names the catalog and profile it scores:

```json
"baseline": { "frameworkId": "cis-intune-win11-v5", "profile": "L1" }
```

The matching file in `data/frameworks/` carries the label, colors, profiles and sections, plus `baselineCatalog`, the path of the catalog. No registry check has a mapping to these frameworks. A consumer that scores frameworks from registry mappings should skip a framework that has `baselineCatalog`.

## What a rule says

```json
{
  "controlId": "2.1",
  "title": "Ensure 'Allow Archive Scanning' is set to 'Allowed'",
  "section": "Defender",
  "profile": "L1",
  "evaluation": "settingsCatalog",
  "settingDefinitionId": "device_vendor_msft_policy_config_defender_allowarchivescanning",
  "valueType": "choice",
  "test": { "op": "in", "values": ["1"] },
  "safeguards": ["10.1"],
  "nist800_53": ["SI-3"]
}
```

`evaluation` says where the evidence is:

| Value | Evidence |
|---|---|
| `settingsCatalog` | A policy from `deviceManagement/configurationPolicies` that contains `settingDefinitionId`, or one of `alternateSettingDefinitionIds`. Endpoint security policies use the same setting IDs. |
| `compliancePolicy` | A `windows10CompliancePolicy` whose `compliancePolicyProperty` holds the value. |
| `manual` | Intune policy data cannot answer it. `manualReason` says why. |

## How to test a value

| `op` | Passes when |
|---|---|
| `in` | The configured option is one of `values`. |
| `notIn` | The configured option is not one of `values`. |
| `equals` | The value equals `value`. |
| `range` | The integer is at least `min` and at most `max`; either can be absent. |
| `notEmpty` | A value is set, and it is not one of `except`. |
| `setEquals` | The configured list has exactly the entries in `items`. |
| `includes` | The configured list has at least the entries in `items`. |
| `keyedIncludes` | In a group setting, each of `keys` has an entry whose value contains every string in `include`. |

Four details matter when you write an evaluator:

- **Options are stored as suffixes.** Graph returns a choice as `<settingDefinitionId>_<option>`. Remove the setting ID and the underscore before comparing.
- **`items` lists accepted spellings.** Each entry is a list such as `["*S-1-5-32-544", "Administrators", "BUILTIN\\Administrators"]`, and any one of them counts as that entry.
- **Compare text without case.** GUIDs, account names and SIDs come back in either case.
- **An empty `items` list means "No One".** Intune stores an empty user right as `<![CDATA[]]>`, in parentheses or not. Treat that value as an empty list.

A setting that no policy configures is not proof of a weak device: Group Policy, a script or the Windows default can still set it. Report that case separately from a policy that sets the wrong value.

## Rebuilding a catalog

`scripts/Build-CisIntuneCatalog.py` reads the licensed benchmark spreadsheet and build kit from a local folder and writes only facts. Neither source is committed ([LICENSES/CIS-CONSUMER-SIDE.md](../LICENSES/CIS-CONSUMER-SIDE.md)).

```bash
python scripts/Build-CisIntuneCatalog.py --source-dir path/to/licensed --explain
```

The kit says which recommendations a policy covers, but not which setting belongs to which recommendation. The script pairs them by name, registry path and order. It stops when a pair looks weak, when a title allows several options, or when a recommendation has no setting. Settle each one in `scripts/cis-intune-overrides.json`:

| Key | Use |
|---|---|
| `setting` | The setting that implements a recommendation. |
| `accept` | The test, when the title allows more than the kit's value. |
| `rule` | A whole rule, for settings that the kit leaves out. |
| `manual` | The reason Intune cannot answer it. A key that ends in a dot covers a section. |
