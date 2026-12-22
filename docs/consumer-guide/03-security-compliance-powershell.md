# 3. Security & Compliance PowerShell

[Back to the consumer guide](../CONSUMER-GUIDE.md)

Security & Compliance PowerShell returns the Microsoft Purview settings: data loss prevention, sensitivity labels, retention, alert policies and eDiscovery cases.

It uses the same module as [Exchange Online PowerShell](02-exchange-online-powershell.md), but connects to another service with `Connect-IPPSSession`. That page covers sessions, `-ErrorAction Stop` and what the errors mean. This page has only what is different.

## Sign in

1. Give the app the **application** permission `Exchange.ManageAsApp` on **Microsoft Exchange Online Protection**. The permission with the same name on Office 365 Exchange Online does not count here.
2. Give its service principal a Microsoft Entra role: Global Reader, Security Reader or Compliance Administrator. Exchange Administrator does not work for this service.
3. Connect with `-AppId`, a certificate and `-Organization`.

`Connect-IPPSSession` has no parameter for a managed identity or a device code. A certificate file with a password also needs `-CertificatePassword`.

| Cloud | `-ConnectionUri` | `-AzureADAuthorizationEndpointUri` |
|---|---|---|
| Commercial and GCC | not needed | not needed |
| GCC High | `https://ps.compliance.protection.office365.us/powershell-liveid/` | `https://login.microsoftonline.us/organizations` |
| DoD | `https://l5.ps.compliance.protection.office365.us/powershell-liveid/` | `https://login.microsoftonline.us/organizations` |

App-only sign-in does not cover eDiscovery. For a person's sign-in, `Get-ComplianceSearch` and its relatives need `-EnableSearchOnlySession`, with version 3.9.0 or later.

## Which cmdlet for what

| To read | Cmdlets |
|---|---|
| Data loss prevention | `Get-DlpCompliancePolicy`, `Get-DlpComplianceRule` |
| Sensitivity labels | `Get-Label`, `Get-LabelPolicy`, `Get-AutoSensitivityLabelPolicy` |
| Retention | `Get-RetentionCompliancePolicy`, `Get-RetentionComplianceRule`, `Get-ComplianceTag` |
| Alert policies | `Get-ProtectionAlert` |
| Role groups in Purview | `Get-RoleGroup`, `Get-RoleGroupMember` |

## Limits and pages

Microsoft publishes no request limits. These cmdlets return the whole list, and there are few of these objects in any tenant, so each list is one call. It is a slower service than Exchange: expect some seconds for each call.

## Traps

- **The audit switch is always off here.** `Get-AdminAuditLogConfig` exists in both services, but in this one `UnifiedAuditLogIngestionEnabled` is `False` even when auditing is on. Read it from Exchange Online PowerShell.
- **The two services share cmdlet names.** `Get-RoleGroup` answers from whichever connection came last. Use a process for each service, or connect with `-Prefix`.
- **Retention details need a switch.** Without `-DistributionDetail`, `DistributionStatus` and the location properties of `Get-RetentionCompliancePolicy` are not accurate. Without `-RetentionRuleTypes`, `HasRules` is always `False`.
- **A policy in test mode does not protect anything.** Check that `Mode` is `Enable`. `TestWithNotifications` and `TestWithoutNotifications` only report.
- **A policy needs a rule.** A data loss prevention policy without an enabled rule does nothing.
- **A label that is not published reaches nobody.** Compare `Get-Label` with the labels in `Get-LabelPolicy`.
- **No policies and no plan look the same.** An empty list from a tenant without the Purview plan is not a finding. Check `/subscribedSkus` first.

## PowerShell

`Read-Exchange` from [page 2](02-exchange-online-powershell.md#powershell) works here without a change.

```powershell
function Get-EnforcedDlpPolicy {
    # Policies that are on and have at least one rule that is on.
    param([object[]]$Policies, [object[]]$Rules)
    $active = @($Rules | Where-Object { -not $_.Disabled } | ForEach-Object { "$($_.ParentPolicyName)" })
    @($Policies | Where-Object { "$($_.Mode)" -eq 'Enable' -and $_.Name -in $active })
}
```

```powershell
# example: read-purview.ps1
$connection = @{
    AppId = $env:APP_ID; Organization = $env:ORGANIZATION; CertificateFilePath = $env:CERTIFICATE_PATH
    ShowBanner = $false; ErrorAction = 'Stop'
}
Connect-IPPSSession @connection
try {
    [ordered]@{
        dlpPolicies = Read-Exchange { Get-DlpCompliancePolicy -ErrorAction Stop }
        dlpRules    = Read-Exchange { Get-DlpComplianceRule -ErrorAction Stop }
        labels      = Read-Exchange { Get-Label -ErrorAction Stop }
        retention   = Read-Exchange { Get-RetentionCompliancePolicy -DistributionDetail -ErrorAction Stop }
    } | ConvertTo-Json -Depth 6 -EnumsAsStrings | Set-Content -Path $env:READ_OUTPUT -Encoding utf8
}
finally {
    Disconnect-ExchangeOnline -Confirm:$false
}
```

## Python

`run_powershell` from [page 2](02-exchange-online-powershell.md#python) runs this script too. Score a pair only when both reads finished.

```python
def enforced_dlp_policies(policies, rules):
    """Policies that are on and have at least one rule that is on."""
    for result in (policies, rules):
        if result.outcome != "ok":
            return result
    active = {rule["ParentPolicyName"] for rule in rules.items if not rule["Disabled"]}
    return ReadResult("ok", [
        policy for policy in policies.items if policy["Mode"] == "Enable" and policy["Name"] in active
    ])
```

```python
# example
purview = run_powershell("read-purview.ps1", {
    "APP_ID": client_id, "ORGANIZATION": organization, "CERTIFICATE_PATH": certificate_path,
})
if "error" not in purview:
    enforced = enforced_dlp_policies(purview["dlpPolicies"], purview["dlpRules"])
```

## Sources

- [Connect to Security & Compliance PowerShell](https://learn.microsoft.com/en-us/powershell/exchange/connect-to-scc-powershell) and [app-only sign-in](https://learn.microsoft.com/en-us/powershell/exchange/app-only-auth-powershell-v2)
- [Turn auditing on or off](https://learn.microsoft.com/en-us/purview/audit-log-enable-disable)
- [Get-RetentionCompliancePolicy](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/get-retentioncompliancepolicy)
