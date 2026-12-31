# CheckID registry schema

This page describes `data/registry.json`. The formal definition is [`data/registry.schema.json`](data/registry.schema.json), and CI validates every build against it.

<!-- facts:version -->
Registry schema **3.10.0**, contract **1.1.0**, built from SCF 2026.1.
<!-- /facts -->

If you come from an older version, read [SCHEMA-MIGRATION-3.0.md](docs/SCHEMA-MIGRATION-3.0.md) (2.x to 3.0, breaking) and [SCHEMA-MIGRATION-3.x.md](docs/SCHEMA-MIGRATION-3.x.md) (fields added since).

## Top level

| Field | Description |
|---|---|
| `schemaVersion` | Version of the CheckID release. Always equal to `ModuleVersion` in `CheckID.psd1` |
| `contractVersion` | Version of the shape and content that consumers rely on. Pin to its major part. See [CROSS-REPO-CONTRACTS.md](docs/CROSS-REPO-CONTRACTS.md) |
| `dataVersion` | Date of the build. Do not pin to it |
| `generatedFrom` | The sources of the build |
| `checks` | The checks, sorted by SCF domain |

## Check

A field without "yes" can be absent.

| Field | Required | Description |
|---|---|---|
| `checkId` | yes | `SERVICE-AREA-NNN`. Never reused, never changes meaning |
| `name` | yes | What the check looks at |
| `category` | yes | Area in the service, such as `MFA` or `SHARING` |
| `collector` | yes | Which collector evaluates it. See the [list](docs/CheckId-Guide.md#collectors) |
| `hasAutomatedCheck` | yes | `false` means that a person has to look |
| `licensing.minimum` | yes | `E3`, `E5` or `AzureSubscription` |
| `scf` | yes | The SCF control behind the check |
| `frameworks` | yes | Framework mappings by key, at least one |
| `impactRating` | yes | `severity` (`Critical`, `High`, `Medium`, `Low`, `Informational`), a short `rationale` for it, and `scfWeighting` (1 to 10) |
| `effort` | yes | How much work the fix is |
| `remediation` | yes | How to fix it, by channel |
| `rationale` | | Why the control exists |
| `impact` | | What happens, or what an attacker can do, when the check fails |
| `contentSource` | with `rationale` or `impact` | Who wrote those two texts |
| `references` | | Links with `url` and `title`, or a `citation` without a link |
| `blastRadius` | | Severity and disruption in one value, such as `high-impact, user-facing` |
| `deprecatedFor` | | The check that replaces this one. Skip checks that have it. See [CHECKID-NAMESPACES.md](docs/CHECKID-NAMESPACES.md) |
| `baseline` | | On roll-up checks: the rule catalog and profile that the check scores. See [BASELINE-CATALOGS.md](docs/BASELINE-CATALOGS.md) |
| `tags` | | Words for search and filters |

### `contentSource`

| Value | Meaning |
|---|---|
| `human-authored` | A person wrote the texts |
| `llm-drafted` | A language model wrote them, and nobody has recorded a review |
| `llm-drafted-reviewed` | A language model wrote them and a person reviewed them |
| `scf-derived` | Taken from SCF |
| `cis-paraphrased` | Based on a CIS recommendation, in other words |
| `placeholder` | Not written yet. `rationale` and `impact` are absent, and `tags` has `needs-authoring`. Show the references instead |

### `scf`

| Field | Description |
|---|---|
| `primaryControlId` | The SCF control, such as `IAC-21.3` |
| `additionalControlIds` | Further SCF controls that add mappings, risks and threats |
| `domain`, `controlName`, `controlDescription`, `controlQuestion` | Text from SCF |
| `relativeWeighting` | Weight that SCF gives the control, 1 to 10 |
| `csfFunction` | NIST CSF 2.0 function |
| `maturityLevels` | Six flags, `cmm0_notPerformed` to `cmm5_improving` |
| `assessmentObjectives` | List of `aoId` and `text` |
| `risks`, `threats` | IDs from the SCF risk and threat lists |

### `frameworks.<key>`

| Field | Description |
|---|---|
| `controlId` | Control in that framework. Several are separated with `;` |
| `title` | Title of the control or controls |
| `profiles` | Baselines or levels, such as `Low` and `Moderate`, or `E3-L1` |
| `source` | Where the mapping comes from: `manual-override`, `cis-paraphrased`, `stig-manual` or `eidsca-crosswalk`. Absent means `scf-derived` |
| `reason` | Why someone added the mapping by hand |

The CIS Microsoft 365 keys can also have `sectionNumber`, `assessmentStatus` (what CIS says: `Automated` or `Manual`), `defaultValue`, `cisSafeguardsByVersion` and `references`.

`cisAuthored` can hold the text that CIS wrote. It is never in the public registry, only in the local copy of a CIS member. See [LICENSES/CIS-CONSUMER-SIDE.md](LICENSES/CIS-CONSUMER-SIDE.md).

### `effort`

| Field | Description |
|---|---|
| `complexity` | 1: one setting without effect on users. 2: a change with little reach. 3: several steps. 4: a policy for the whole organization, best in stages. 5: a project with several teams |
| `isPhased`, `phaseCount` | Whether the change needs stages, and how many. DMARC, for example, goes from monitor to quarantine to reject |
| `disruptionRisk` | Whether the change can disturb users, services or admins |
| `disruptionScope` | `user-facing`, `admin-only` or `service`. Absent without a risk |
| `overrideReason` | Why a person changed the calculated values |

### `remediation`

At least one of these is present:

| Channel | Fields |
|---|---|
| `portal` | `path`, `steps`, `learnUrl`, `learnTitle`, `pathAsOfVersion`, `pathStaleness`. Show the Learn link first, because menus move |
| `powershell` | `command`, `module`, `requiresAdmin` |
| `graph` | `endpoint`, `method`, `body` |
| `cli` | `command` |
| `notes` | Text that fits no other channel |

## Example

A real check. Long lists show one entry, long texts are cut, and only three of its frameworks are shown.

<!-- facts:example -->
```json
{
  "checkId": "TEAMS-MEETING-001",
  "name": "Ensure anonymous users can't join a meeting",
  "category": "MEETING",
  "collector": "Teams",
  "hasAutomatedCheck": true,
  "licensing": {
    "minimum": "E3"
  },
  "scf": {
    "primaryControlId": "END-14",
    "additionalControlIds": [
      "IAC-20",
      "..."
    ],
    "domain": "Endpoint Security",
    "controlName": "Does the organization unplug or prohibit the remote activation of collaborative computing devices with the following ...",
    "controlDescription": "Does the organization unplug or prohibit the remote activation of collaborative computing devices with the following ...",
    "relativeWeighting": 9,
    "csfFunction": "Protect",
    "maturityLevels": {
      "cmm0_notPerformed": false,
      "cmm1_informal": false,
      "cmm2_planned": false,
      "cmm3_defined": false,
      "cmm4_controlled": false,
      "cmm5_improving": false
    },
    "assessmentObjectives": [
      {
        "aoId": "END-14_A01",
        "text": "collaborative computing devices are identified."
      },
      "..."
    ],
    "risks": [
      "R-AC-1",
      "..."
    ],
    "threats": [
      "MT-1",
      "..."
    ]
  },
  "frameworks": {
    "nist-800-53": {
      "controlId": "AC-02;AC-03;AC-05;AC-06;SC-15;SC-15(01);SI-03;SI-04;SI-05;SI-07;SI-10",
      "title": "Collaborative Computing Devices and Applications; Information Input Validation",
      "profiles": [
        "Low",
        "..."
      ]
    },
    "cis-m365-v7": {
      "controlId": "8.5.1",
      "title": "Ensure anonymous users can't join a meeting",
      "profiles": [
        "E3-L2",
        "..."
      ],
      "sectionNumber": 8,
      "assessmentStatus": "Automated",
      "defaultValue": "On (True)",
      "cisSafeguardsByVersion": {
        "v8": {
          "ig1": [
            "0.0"
          ]
        },
        "v7": {
          "ig1": [
            "0.0"
          ]
        }
      },
      "references": [
        {
          "url": "https://learn.microsoft.com/en-us/defender-office-365/step-by-step-guides/reducing-attack-surface-in-microsoft-teams?..."
        },
        "..."
      ]
    },
    "nist-csf": {
      "controlId": "PR.AA-03;PR.AA-05",
      "title": "Users, services, and hardware are authenticated; Access permissions, entitlements, and authorizations are defined in ...",
      "source": "manual-override"
    }
  },
  "impactRating": {
    "severity": "High",
    "rationale": "Failure to unplug or prohibit the remote activation of collaborative computing devices with the following exceptions:...",
    "scfWeighting": 9
  },
  "effort": {
    "complexity": 2,
    "isPhased": false,
    "phaseCount": 1,
    "disruptionRisk": true,
    "disruptionScope": "user-facing",
    "overrideReason": "Blocking anonymous meeting join is a policy change that affects users who regularly invite external parties to meetin..."
  },
  "remediation": {
    "powershell": {
      "command": "Set-CsTeamsMeetingPolicy -Identity Global -AllowAnonymousUsersToJoinMeeting $false"
    },
    "portal": {
      "path": "Teams admin center > Meetings > Meeting policies > Global (Org-wide default) > Anonymous users can join a meeting: Off",
      "steps": [
        "Teams admin center",
        "..."
      ],
      "pathAsOfVersion": "v3.8.0",
      "pathStaleness": "verified",
      "learnUrl": "https://learn.microsoft.com/en-us/microsoftteams/settings-policies-reference",
      "learnTitle": "Teams settings and policies reference"
    }
  },
  "impact": "Meeting links forwarded or accidentally shared publicly allow unauthorized parties to join internal meetings. Sensiti...",
  "rationale": "Anonymous meeting join allows any user with the meeting link — including those without an account — to join Teams mee...",
  "contentSource": "llm-drafted",
  "references": [
    {
      "url": "https://learn.microsoft.com/en-us/microsoftteams/settings-policies-reference",
      "title": "Microsoft Learn — Teams settings and policies reference"
    },
    "..."
  ],
  "blastRadius": "medium-impact, user-facing",
  "tags": [
    "collaboration",
    "..."
  ]
}
```
<!-- /facts -->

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

The numbers in the last column are the framework IDs in the SCF database. [`data/scf-framework-map.json`](data/scf-framework-map.json) holds them.

## When fields arrived

| Version | Change |
|---|---|
| Next release | `contractVersion`, `contentSource`, `blastRadius` |
| 3.8.0 | `deprecatedFor`, `baseline`, and the Learn link and path age on `remediation.portal` |
| 3.4.0 | CIS details on `frameworks.cis-m365-v6`, and `cisAuthored` for local copies |
| 3.0.0 | **Breaking.** `remediation` became an object. Mappings gained `source` and `reason`. `effort.overrideReason` |
| 2.11.0 | `rationale`, `impact`, `references`, `tags` |
| 2.9.0 | `effort` |
| 2.0.0 | **Breaking.** `scf` added, framework keys changed to the form `cis-m365-v6`, `licensing` became an object |
