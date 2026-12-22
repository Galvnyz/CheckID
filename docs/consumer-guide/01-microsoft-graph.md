# 1. Microsoft Graph

[Back to the consumer guide](../CONSUMER-GUIDE.md)

Most checks read from Microsoft Graph: users, roles, Conditional Access, authentication methods, apps, Intune, and part of the SharePoint settings.

## Sign in

An app registration needs **application** permissions with admin consent. A person's sign-in needs the **delegated** permission and also a role that may see the data.

| To read | Permission |
|---|---|
| Users, groups, domains, organization settings | `Directory.Read.All` |
| Role assignments, and Privileged Identity Management | `RoleManagement.Read.Directory`, `RoleManagementPolicy.Read.Directory` |
| Conditional Access and other policies | `Policy.Read.All` |
| Registered authentication methods | `UserAuthenticationMethod.Read.All`, `AuditLog.Read.All` |
| Risk policies and risky users | `IdentityRiskEvent.Read.All`, `IdentityRiskyUser.Read.All` |
| Intune policies, and apps | `DeviceManagementConfiguration.Read.All`, `DeviceManagementApps.Read.All` |
| SharePoint tenant settings | `SharePointTenantSettings.Read.All` |
| Secure Score | `SecurityEvents.Read.All` |

A permission that an administrator grants after sign-in is not in the token yet. Sign in again before you report it as missing.

| Cloud | Graph host | Sign-in host |
|---|---|---|
| Commercial and GCC | `graph.microsoft.com` | `login.microsoftonline.com` |
| GCC High | `graph.microsoft.us` | `login.microsoftonline.us` |
| DoD | `dod-graph.microsoft.us` | `login.microsoftonline.us` |

Some features are not in the government clouds. An endpoint that is missing there is not a finding about the tenant.

## Limits

[Graph limits](https://learn.microsoft.com/en-us/graph/throttling-limits) apply to each app in each tenant unless the table says otherwise. The service with the lowest limit decides the pace.

| Service | Limit |
|---|---|
| All of Graph | 130,000 requests in 10 seconds for each app, across all tenants |
| Users, groups, apps, roles | 3,500, 5,000 or 8,000 units in 10 seconds, for tenants with fewer than 50, up to 500, and more than 500 users. A list of users costs 2 units, group members 3. |
| Sign-in and audit reports | 5 requests in 10 seconds |
| `signInActivity` on users | 10 requests a minute |
| Intune | 1,000 requests in 20 seconds, and 2,000 for all apps together |
| Conditional Access and identity protection | 1 request a second for the tenant, all apps together |

- On HTTP 429, wait for the time in `Retry-After`. Conditional Access and identity protection do not send that header, so use a growing delay there.
- Requests that are refused also count, so a loop without a wait keeps itself throttled.
- `$select` makes a request cheaper and faster. Ask for the fields you score.
- A `$batch` holds 20 requests and saves round trips, not units. The batch answers 200 even when a request inside it was throttled. Check the status of each one, and repeat only those that failed.

## Pages

Follow `@odata.nextLink` until it is gone.

- Use the link as it is. Do not take the skip token out of it and build your own.
- An empty page can still have a next link.
- `$top` sets a page size, not a total, and each endpoint has its own default and maximum. Never assume that one page is all.
- A query that needs `ConsistencyLevel: eventual` needs that header on each page.

## What an error means

Match on `error.code`. Microsoft changes the wording of `message`, but for a few errors the text is all there is.

| Answer | Outcome |
|---|---|
| 200 with an empty `value` | `ok`. The tenant has none. |
| 401 | `denied`. The token is missing, expired, or for another host. |
| 403 `Authorization_RequestDenied`, `Forbidden`, `accessDenied` | `denied`, unless the tenant has no plan for the feature. |
| 403 `Authentication_RequestFromNonPremiumTenantOrB2CTenant` | `unlicensed`. Sign-in reports need Microsoft Entra ID P1. |
| 400 or 403 with `AadPremiumLicenseRequired`, or "Request not applicable to target tenant" | `unlicensed`. The second is Intune. |
| 404 | `absent`. An unused directory role and missing company branding both answer 404. |
| 429, 502, 503, 504 after the last retry | `failed` |

**Seen in practice:** an app and an administrator can get different answers to the same request, so a 403 for the app does not prove that the tenant lacks the feature.

## Traps

- **v1.0 and beta return different fields.** A field that is only in beta is missing from v1.0 without an error. Record which version a check needs.
- **A policy in report-only mode is not on.** Conditional Access `state` can be `enabledForReportingButNotEnforced`.
- **Intune keeps policies in three places:** `configurationPolicies`, `deviceConfigurations` and `intents`. A policy without an assignment applies to nobody.
- **Built-in roles:** match on `roleTemplateId`, never on the name. [`data/role-tiers.json`](../../data/role-tiers.json) has the IDs.
- **Microsoft's own apps** are in the list of service principals too. [`data/microsoft-first-party-appids.json`](../../data/microsoft-first-party-appids.json) tells them apart.

## PowerShell

```powershell
$licenseError = 'NonPremiumTenant|PremiumLicenseRequired|not applicable to target tenant'

$graphClassify = {
    param($Response)
    $code = $Response.Body.error.code
    $reason = "HTTP $($Response.StatusCode) $code".Trim()
    if ("$code $($Response.Body.error.message)" -match $licenseError) { return New-ReadResult unlicensed -Reason $reason }
    switch ($Response.StatusCode) {
        { $_ -in 401, 403 } { return New-ReadResult denied -Reason $reason }
        404 { return New-ReadResult absent -Reason $reason }
        default { return New-ReadResult failed -Reason $reason }
    }
}

$graphSend = {
    param($Uri)
    $request = @{
        Method = 'GET'; Uri = $Uri; OutputType = 'PSObject'; SkipHttpErrorCheck = $true
        StatusCodeVariable = 'status'; ResponseHeadersVariable = 'headers'
    }
    $body = Invoke-MgGraphRequest @request
    [pscustomobject]@{ StatusCode = [int]$status; Headers = $headers; Body = $body }
}

function Read-Graph {
    param([Parameter(Mandatory)][string]$Path)
    Read-AllPages -Send $graphSend -Uri "https://graph.microsoft.com$Path" -NextLink '@odata.nextLink' -Classify $graphClassify
}
```

```powershell
# example
Connect-MgGraph -ClientId $clientId -TenantId $tenantId -CertificateThumbprint $thumbprint -NoWelcome
$policies = Read-Graph '/v1.0/identity/conditionalAccess/policies'
if ($policies.Outcome -eq 'ok') {
    $enforced = @($policies.Items | Where-Object state -EQ 'enabled')
}
else {
    Write-Warning "Conditional Access was not collected: $($policies.Reason)"
}
```

## Python

```python
import re

LICENSE_ERROR = re.compile(r"NonPremiumTenant|PremiumLicenseRequired|not applicable to target tenant", re.I)


def graph_classify(response):
    try:
        error = response.json().get("error", {})
    except ValueError:
        error = {}
    code = error.get("code", "")
    reason = f"HTTP {response.status_code} {code}".strip()
    if LICENSE_ERROR.search(f"{code} {error.get('message', '')}"):
        return "unlicensed", reason
    outcome = {401: "denied", 403: "denied", 404: "absent"}.get(response.status_code, "failed")
    return outcome, reason


def read_graph(session, path):
    return read_pages(session, f"https://graph.microsoft.com{path}", "@odata.nextLink", graph_classify)
```

```python
# example
import requests
from azure.identity import CertificateCredential

credential = CertificateCredential(tenant_id, client_id, certificate_path)
session = requests.Session()
session.headers["Authorization"] = "Bearer " + credential.get_token("https://graph.microsoft.com/.default").token

policies = read_graph(session, "/v1.0/identity/conditionalAccess/policies")
if policies.outcome == "ok":
    enforced = [policy for policy in policies.items if policy["state"] == "enabled"]
else:
    print(f"Conditional Access was not collected: {policies.reason}")
```

## Sources

- [Throttling limits](https://learn.microsoft.com/en-us/graph/throttling-limits) and [throttling guidance](https://learn.microsoft.com/en-us/graph/throttling)
- [Paging](https://learn.microsoft.com/en-us/graph/paging), [errors](https://learn.microsoft.com/en-us/graph/errors) and [permissions](https://learn.microsoft.com/en-us/graph/permissions-reference)
- [National clouds](https://learn.microsoft.com/en-us/graph/deployments)
