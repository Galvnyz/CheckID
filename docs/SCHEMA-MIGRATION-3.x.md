# Schema changes in the 3.x line

> **Audience:** maintainers of tools that read `registry.json` (M365-Assess, M365-Remediate, StrykerScan, EZ-CMMC and others).
>
> Everything on this page is additive: new fields are optional and no field was removed. A consumer that ignores them keeps working. For the breaking change from 2.x, see [SCHEMA-MIGRATION-3.0.md](SCHEMA-MIGRATION-3.0.md).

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

### CIS baseline catalogs

`baseline` on a check, and `baselineCatalog` in a framework file, point to the rule catalogs in `data/baselines/`. See [BASELINE-CATALOGS.md](BASELINE-CATALOGS.md).
