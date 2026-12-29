# Reference data

> **Audience:** people who write collectors that read CheckID, such as M365-Assess, and people who maintain these files.

Some checks need a list that no tenant returns: which admin roles are dangerous, which apps belong to Microsoft, which mail flow rule actions attackers use. CheckID keeps those lists, so each tool does not have to keep its own.

| File | Answers | `id` | Classes |
|---|---|---|---|
| [`data/role-tiers.json`](../data/role-tiers.json) | How much damage can someone with this Microsoft Entra role do? | Role template ID | `tier-0`, `tier-1`, `tier-2` |
| [`data/microsoft-first-party-appids.json`](../data/microsoft-first-party-appids.json) | Does this app belong to Microsoft? | Application ID, or tenant ID of the publisher | `first-party-app`, `owner-tenant` |
| [`data/transport-rule-actions.json`](../data/transport-rule-actions.json) | Does this mail flow rule need a look? | Parameter name on `New-TransportRule` | `benign`, `suspicious`, `hostile` |
| [`data/power-platform-connectors.json`](../data/power-platform-connectors.json) | Which data group should this connector be in? | Connector ID, such as `shared_sql` | `business`, `non-business`, `blocked` |

They are lists of things that Microsoft makes, with a judgment from CheckID. They do not map checks to frameworks.

## The common shape

Every file has the same top level and the same five fields on each entry, so one loader reads them all. [`data/reference-data.schema.json`](../data/reference-data.schema.json) defines the shape. Each file also has its own schema with its classes and extra fields.

```jsonc
{
  "$schema": "./role-tiers.schema.json",
  "description": "What the file is for",
  "version": "1.1.0",
  "lastReviewed": "2026-12-22",
  "classifications": {
    "tier-0": { "label": "Control Plane", "description": "Roles that can compromise the entire Entra ID directory or escalate to full control" }
  },
  "sources": [{ "url": "https://learn.microsoft.com/...", "title": "Microsoft Entra built-in roles" }],
  "entries": [
    {
      "id": "62e90394-69f5-4237-9190-012177145e10",
      "displayName": "Global Administrator",
      "classification": "tier-0",
      "microsoftPrivileged": true,
      "rationale": "Controls every setting in the directory and can take access to every service and Azure subscription.",
      "source": "https://learn.microsoft.com/...",
      "lastReviewed": "2026-12-22"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `id` | The identifier Microsoft uses. Compare it without regard to case. |
| `displayName` | The name to show to people. Never match on it, because Microsoft renames things. |
| `classification` | One of the keys in `classifications`. Take the label and description for a report from there. |
| `source` | The page that supports the entry, or `msft-1p` when Microsoft uses the identifier but no public page lists it. |
| `lastReviewed` | The date the entry was last compared with its source. |

## Load a file

Take the file from a CheckID **release tag**, never from `main`, and ship it with your tool. Do not download it during an assessment.

```powershell
$roles = Get-Content -Path './controls/role-tiers.json' -Raw | ConvertFrom-Json
$roleById = @{}                                  # PowerShell hashtables ignore case
foreach ($entry in $roles.entries) { $roleById[$entry.id] = $entry }

$roleById[$assignment.roleDefinitionId].classification
```

```python
import json
from pathlib import Path

roles = json.loads(Path("controls/role-tiers.json").read_text(encoding="utf-8"))
role_by_id = {entry["id"].lower(): entry for entry in roles["entries"]}

entry = role_by_id.get(assignment["roleDefinitionId"].lower())
```

**An identifier that is not in the file is not a pass.** Each file says what a missing entry means:

| File | When the identifier is missing |
|---|---|
| `role-tiers.json` | The role is not privileged. A custom role is never in the list, so look at its permissions. |
| `microsoft-first-party-appids.json` | The app is not known to belong to Microsoft. That alone does not make it hostile. |
| `transport-rule-actions.json` | Microsoft added an action. Report it for review. |
| `power-platform-connectors.json` | Use `defaultClassification`. |

## Use each file

### Admin roles

Compare `roleDefinitionId` on a role assignment with `id`. Include roles held through a group and roles a user can activate in Privileged Identity Management.

`microsoftPrivileged` says whether Microsoft puts the privileged label on the role. The tier is CheckID's judgment. Microsoft has no official Tier 0 list. Two rules decide the tier:

- **Tier 0**: the role can take over the directory by itself. It can give itself Global Administrator, reset a Global Administrator's password, or decide how everyone signs in.
- **Tier 1**: the role controls a whole service or many users. Some Tier 1 roles can still reach Tier 0. An Application Administrator, for example, can add a credential to an app that has high permissions.

### Microsoft apps

Compare `appId` on the service principal with the `first-party-app` entries first. If there is no match, compare `appOwnerOrganizationId` with the `owner-tenant` entries. Never trust the display name, because anyone can name an app "Microsoft Teams".

### Mail flow rule actions

`Get-TransportRule` returns one property for each action, with the same name as the parameter. An action is in use when its property has a value and is not `False`.

1. Look up the class of each action that is in use.
2. Read `raiseWhen`. Each item is a condition that makes the action more serious. Use the most serious class that matches.
3. The rule has the class of its most serious action.

| `test` | True when |
|---|---|
| `equals` | The property is `value`, without regard to case. |
| `matches` | The property matches the regular expression in `value`. |
| `recipientOutsideTenant` | The property has an address whose domain is not in `Get-AcceptedDomain`. |

```powershell
$actions = (Get-Content -Path './controls/transport-rule-actions.json' -Raw | ConvertFrom-Json).entries
$rank = @{ benign = 0; suspicious = 1; hostile = 2 }
$ownDomains = (Get-AcceptedDomain).DomainName

foreach ($rule in Get-TransportRule) {
    $worst = 'benign'
    foreach ($action in $actions) {
        $value = $rule.($action.id)
        if (-not $value) { continue }            # not in use: empty or False
        $classes = @($action.classification)
        foreach ($raise in $action.raiseWhen) {
            $hit = switch ($raise.test) {
                'equals'                 { @($value) -contains $raise.value }
                'matches'                { "$value" -match $raise.value }
                'recipientOutsideTenant' { @($value | Where-Object { ("$_" -split '@')[-1] -notin $ownDomains }).Count -gt 0 }
            }
            if ($hit) { $classes += $raise.classification }
        }
        foreach ($class in $classes) { if ($rank[$class] -gt $rank[$worst]) { $worst = $class } }
    }
    [pscustomobject]@{ Rule = $rule.Name; State = $rule.State; Class = $worst }
}
```

A class is a reason to look, not proof of an attack. Many organizations copy mail to an outside archive on purpose. Show the rule, the action and the reason, and let a person decide.

### Power Platform connectors

Compare the connector IDs in each data group of `Get-DlpPolicy` with `id`. The IDs in a policy can have a path in front, such as `/providers/Microsoft.PowerApps/apis/shared_sql`, so compare the last part.

The classes are a starting point for the **default environment**, where every user can build. They follow Microsoft's advice to allow Microsoft 365 connectors there and block the rest. An organization can have a good reason to allow a blocked connector in a separate environment, so report a difference for review and not as a failure.

`blockable` is `false` for connectors that Microsoft does not let a policy block. Never report those as "should be blocked".

The file has the connectors that matter most, not all of the more than 1,000 that exist.

## Older layouts

Two files had a different layout before v3.8.0. They still carry it next to `entries`, so existing consumers keep working. It goes away in v4.0.0.

| File | Older fields | Use instead |
|---|---|---|
| `role-tiers.json` | `tiers.<n>.roles` | `entries` with `classification` `tier-<n>` |
| `microsoft-first-party-appids.json` | `appIds`, `ownerTenantIds`, `lastUpdated` | `entries` with `classification` `first-party-app` or `owner-tenant`, and `lastReviewed` |

## Change a file

1. Edit `entries` only. Set `source` and `lastReviewed` on every entry you add or check.
2. Raise `version`: major when an ID or class goes away, minor when entries or classes change, patch for text.
3. Run `python3 scripts/Build-ReferenceData.py`. It writes the older layouts.
4. Run `python3 scripts/Build-ReferenceData.py --check` and `Invoke-Pester tests/reference-data.Tests.ps1`. CI runs both.

Review each file once a quarter, and when Microsoft announces a new role, connector or rule action. Copy identifiers from Microsoft's page and not from memory. Two role IDs in the first version were wrong, and nothing failed. The checks just stopped seeing those administrators.

## Related files

These files also help collectors, but they have their own layouts because they map one thing to another:

| File | Maps |
|---|---|
| [`data/tier0-permissions.json`](../data/tier0-permissions.json) | Microsoft Graph application permissions to the way each one leads to Global Administrator |
| [`data/mitre-technique-map.json`](../data/mitre-technique-map.json) | Checks to MITRE ATT&CK techniques |
| [`data/sku-feature-map.json`](../data/sku-feature-map.json) | Microsoft 365 licenses to the features they include |

### Reading the license map

`data/sku-feature-map.json` answers two questions for each feature: does the tenant own it, and is it turned on.

- **Owned:** one enabled plan from `servicePlans` is enough. Compare with `servicePlanName` in `/subscribedSkus`. The names cover enterprise, small business, frontline, education and government plans. When the tenant has none of them, `licenseName` is the name to show.
- **Turned on:** `presenceChecks` lists the few checks that show it. `detectionChecks` is the full list, and most of those checks measure hardening. A tenant can fail most of them and still use the feature.
- **No check shows it:** `presenceChecks` is empty and `presenceNote` says what to look at: the API and permission, the cmdlet, or the place in the portal. If you can't read that, report the feature as not verified, not as unused. When no check covers the feature at all, `detectionChecks` is empty too.
- **`kind`:** `feature` is something a tenant can start using, such as Safe Links. `setting` is hardening of a service that is always on, such as SharePoint sharing, so don't list it as unused.
- **Effort:** `effortTier` and `quickWin` follow `estimatedEffort`. Low is a Quick Win, High is Strategic.

`tests/SkuFeatureMap.Tests.ps1` compares every plan name with Microsoft's [published list](https://learn.microsoft.com/en-us/entra/identity/users/licensing-service-plan-reference), and checks which features eight common products include.
