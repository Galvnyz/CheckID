# Schema changes in the 3.x line

> **Audience:** maintainers of tools that read `registry.json` (M365-Assess, M365-Remediate, StrykerScan, EZ-CMMC and others).
>
> Everything on this page is additive: new fields are optional and no field was removed. A consumer that ignores them keeps working. For the breaking change from 2.x, see [SCHEMA-MIGRATION-3.0.md](SCHEMA-MIGRATION-3.0.md).

## Next release

### Contract version ([#390](https://github.com/Galvnyz/CheckID/issues/390))

`registry.json` has a new top-level field:

```jsonc
{ "schemaVersion": "3.10.0", "contractVersion": "1.1.0", "dataVersion": "2026-12-29" }
```

`contractVersion` moves only when the shape or content of the registry changes in a way that a consumer can notice. Pin its major part. [CROSS-REPO-CONTRACTS.md](CROSS-REPO-CONTRACTS.md) has the rules, and [contract-gate.md](consumer-guide/contract-gate.md) shows how to test the pin in your CI. If the field is absent, you have a release from 3.0.0 to 3.9.0, which counts as `1.0.0`.

### Who wrote the texts ([#270](https://github.com/Galvnyz/CheckID/issues/270))

`contentSource` says who wrote `rationale` and `impact`. [SCHEMA.md](../SCHEMA.md#contentsource) lists the values. Show a note for `llm-drafted` if your readers need to know, and show the references for `placeholder`.

### Severity and disruption in one value ([#280](https://github.com/Galvnyz/CheckID/issues/280))

`blastRadius` joins the severity with `effort.disruptionScope`, for a column or a filter:

```jsonc
"blastRadius": "high-impact, user-facing"
```

The first part is `high`, `medium`, `low` or `minimal`, from Critical, High, Medium and the rest. The field is absent when the change disturbs nobody.

### Texts and links for every Critical and High check ([#277](https://github.com/Galvnyz/CheckID/issues/277))

These checks now all have `rationale`, `impact` and at least two `references`, also the ones for Azure and Windows. Medium and Low checks for Azure and Windows often still have none.

## v3.8.0

### Portal remediation: Microsoft Learn links and path age ([#362](https://github.com/Galvnyz/CheckID/issues/362))

Microsoft moves admin center menus often, so a click path goes out of date. `remediation.portal` can now carry the page that Microsoft keeps current, and says when the path was last checked.

```jsonc
"portal": {
  "path": "Microsoft Entra admin center > Entra ID > Authentication methods > Registration campaign > Edit > State: Enabled, include All users",
  "steps": ["Microsoft Entra admin center", "Entra ID", "Authentication methods", "Registration campaign", "Edit", "State: Enabled, include All users"],
  "pathAsOfVersion": "v3.8.0",
  "pathStaleness": "verified",
  "learnUrl": "https://learn.microsoft.com/en-us/entra/identity/authentication/how-to-mfa-registration-campaign",
  "learnTitle": "How to run a registration campaign to set up Microsoft Authenticator"
}
```

| Field | Meaning |
|---|---|
| `learnUrl` | Microsoft Learn page that documents the setting. Always present together with `learnTitle`. Absent when Microsoft has no such page. |
| `learnTitle` | Link text. |
| `pathAsOfVersion` | CheckID release in which `path` was last checked. |
| `pathStaleness` | `verified`: current Microsoft documentation shows the page in this place. `may-rot`: not confirmed, or Microsoft is moving the menu. `deprecated`: Microsoft is retiring the page. |

**Which checks have them.** Every Microsoft 365 check with a portal path, and the `AZ-IDENTITY-*` checks in the Microsoft Entra admin center. Azure Portal and Group Policy paths do not have these fields yet.

**How to render them.** Show the Learn link first and the path as a quick reference:

```javascript
const portal = check.remediation.portal;

{portal?.learnUrl && <a href={portal.learnUrl}>{portal.learnTitle}</a>}
{portal?.path && (
  <span>
    {portal.path}
    {portal.pathStaleness !== "verified" && portal.pathAsOfVersion &&
      ` (as of CheckID ${portal.pathAsOfVersion}; follow the link if the menu looks different)`}
  </span>
)}
```

**Changed values.** The portal name at the start of `path` is now the same for every check of a portal. If you match on it, update your list:

| Was | Now |
|---|---|
| `Entra admin center` | `Microsoft Entra admin center` |
| `Intune`, `Intune admin center` | `Microsoft Intune admin center` |
| `Security admin center`, `Defender portal`, `security.microsoft.com` | `Microsoft Defender portal` |
| `M365 admin center` | `Microsoft 365 admin center` |
| `Microsoft Purview` | `Microsoft Purview portal` |
| `Power BI Admin portal` | `Fabric admin portal` |

[ADR 0002](adr/0002-portal-path-vocabulary.md) has the full list.

**Removed paths.** `SPO-B2B-001`, `SPO-MALWARE-002`, `SPO-SCRIPT-001` and `SPO-LOOP-002` no longer have a `portal` block, because the admin center has no such setting. They have a `powershell` command instead.

### When you add or change a portal path

1. Find the setting on Microsoft Learn and use the menu names from that page.
2. Set `learnUrl`, `learnTitle`, `pathAsOfVersion` (the next CheckID release) and `pathStaleness`.
3. Keep `steps` equal to `path` split on ` > `.
4. Run `Invoke-Pester tests/portal-paths.Tests.ps1`.

### Deprecated checks ([#386](https://github.com/Galvnyz/CheckID/issues/386), [#387](https://github.com/Galvnyz/CheckID/issues/387))

62 checks covered a setting that another check also covers. They stay in the registry until v4.0.0 and carry a new optional field with the ID to use instead:

```jsonc
{ "checkId": "PBI-PUBLISH-001", "deprecatedFor": "POWERBI-SHARING-001" }
```

To migrate:

1. Skip checks that have `deprecatedFor` when you evaluate or count checks. In PowerShell, use `Get-CheckRegistry -ExcludeDeprecated`.
2. Follow `deprecatedFor` when you look up a stored result, baseline or ticket. The target is always a current check, so one step is enough.
3. Before v4.0.0, replace the old IDs in your own collectors and maps.

The families are `PBI-*`, three `EXO-*` policy checks, most Microsoft Entra settings under `AZ-IDENTITY-*`, and 13 single duplicates. [CHECKID-NAMESPACES.md](CHECKID-NAMESPACES.md) lists every pair, and says which prefix a new check gets.

### Reference data ([#388](https://github.com/Galvnyz/CheckID/issues/388))

Four files outside the registry now share one shape: `role-tiers.json`, `microsoft-first-party-appids.json`, and two new ones, `transport-rule-actions.json` and `power-platform-connectors.json`. Each has an `entries` list with `id`, `displayName`, `classification`, `source` and `lastReviewed`. [REFERENCE-DATA.md](REFERENCE-DATA.md) explains how to read them.

To migrate:

1. Read `entries` in place of `tiers` in `role-tiers.json`, and in place of `appIds` and `ownerTenantIds` in `microsoft-first-party-appids.json`. The older fields stay until v4.0.0.
2. **Take the new `role-tiers.json` even if you change nothing else.** The IDs of Teams Administrator and Fabric Administrator were wrong. Three roles join Tier 0 and 19 join Tier 1, so checks on administrators can find more accounts. `tiers` also gains the key `"2"`.

### CIS baseline catalogs

`baseline` on a check, and `baselineCatalog` in a framework file, point to the rule catalogs in `data/baselines/`. See [BASELINE-CATALOGS.md](BASELINE-CATALOGS.md).
