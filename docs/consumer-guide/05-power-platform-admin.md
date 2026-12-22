# 5. Power Platform and Fabric admin APIs

[Back to the consumer guide](../CONSUMER-GUIDE.md)

Power Apps, Power Automate and Power BI settings are not in Microsoft Graph. They come from two services with separate sign-ins:

- **Power Platform:** environments, data policies, tenant settings, tenant isolation.
- **Microsoft Fabric:** the tenant settings of Power BI and Fabric.

## Power Platform: sign in

No Graph permission helps here. A Power Platform administrator has to register your app once, as a person:

```powershell
# example: run once, in Windows PowerShell 5.1
Install-Module -Name Microsoft.PowerApps.Administration.PowerShell -Scope CurrentUser
Add-PowerAppsAccount -Endpoint prod -TenantID $tenantId
New-PowerAppManagementApp -ApplicationId $clientId
```

Tell the customer what this means before they run it: **the app gets the same rights as a Power Platform administrator**, not read access. An app cannot register itself. `Remove-PowerAppManagementApp -ApplicationId $clientId` takes the rights away again, so make that a step at the end of a one-time assessment.

Microsoft has a narrower way in preview: a **Power Platform reader** role that you assign through `api.powerplatform.com`. Prefer it when it leaves preview and covers the calls that you need.

After that, the app signs in with a secret or a certificate.

| Cloud | API host | Token scope |
|---|---|---|
| Commercial | `api.bap.microsoft.com` | `https://service.powerapps.com//.default` |
| GCC | `gov.api.bap.microsoft.us` | `https://gov.service.powerapps.us//.default` |
| GCC High | `high.api.bap.microsoft.us` | `https://high.service.powerapps.us//.default` |
| DoD | `api.appsplatform.us` | `https://service.apps.appsplatform.us//.default` |

The two slashes before `.default` are right: the name of the resource ends in a slash. GCC uses its own host here, although it shares the commercial host for Graph. GCC High and DoD sign in at `login.microsoftonline.us`.

## Power Platform: module or REST

`Microsoft.PowerApps.Administration.PowerShell` runs only in **Windows PowerShell 5.1**. A tool on PowerShell 7 or Python calls the REST service behind it. These calls hold what most checks need:

| To read | Call, after the API host |
|---|---|
| Environments | `GET /providers/Microsoft.BusinessAppPlatform/scopes/admin/environments?api-version=2023-06-01` |
| Data policies | `GET /providers/Microsoft.BusinessAppPlatform/scopes/admin/apiPolicies?api-version=2016-11-01` |
| Tenant settings | `POST /providers/Microsoft.BusinessAppPlatform/listTenantSettings?api-version=2023-06-01`, which only reads |
| Tenant isolation | `GET /providers/PowerPlatform.Governance/v1/tenants/<tenant ID>/tenantIsolationPolicy?api-version=2020-06-01` |

**Seen in practice:** these four calls work with an app. Flow cmdlets work with an app only where they need no license, because an app cannot have one.

## Fabric: sign in

The tenant settings of Power BI come from `GET https://api.fabric.microsoft.com/v1/admin/tenantsettings`.

- **A person** needs the Fabric administrator role and the scope `Tenant.Read.All`.
- **An app** needs no permission at all. A Fabric administrator adds it to a security group and turns on **Service principals can access read-only admin APIs** for that group, under **Tenant settings** > **Admin API settings**.
- That app must have **no** application permissions for Power BI that need admin consent. With one of those, the call is refused.
- The token scope is `https://api.fabric.microsoft.com/.default`.

**Seen in practice:** the address `admin/tenantSettings` on `api.powerbi.com` does not exist and answers 404, also through `Invoke-PowerBIRestMethod`. Only the commercial host is documented, so report the government clouds as not collected.

## Limits

- **Fabric tenant settings:** 25 requests a minute, with `Retry-After` on HTTP 429. One read for each run is enough.
- **Power Platform:** Microsoft publishes no numbers for these calls. Read each list once, and use the shared retry for 429 and 503.

## Pages

- **Power Platform** puts the address of the next page in `nextLink`, without the `@odata.` in front. Large tenants have hundreds of environments, so follow it.
- **Fabric** puts it in `continuationUri`, and leaves that out on the last page.
- **Tenant settings and tenant isolation** of Power Platform are single objects, not lists.

## What an error means

| Answer | Outcome |
|---|---|
| 401 or 403 from Power Platform | `denied`. Almost always, nobody registered the app. Name `New-PowerAppManagementApp` in the reason. |
| 401 or 403 from Fabric | `denied`. The Fabric setting is off, the app is not in the group, or it has a Power BI permission. |
| 200 with `null` for tenant isolation | `ok`, with nothing in it. Nobody has set it up, so it is off. |
| A setting is missing from the object | Unknown. It is not `false`. |
| 429, 502, 503, 504 after the last retry | `failed` |

Every tenant has a default environment, also without a paid plan. An empty list of environments therefore means that something went wrong.

## Traps

- **No data policy means no protection.** Every connector is allowed then, so an empty list from a finished read is a finding.
- **A data policy covers only some environments.** Without `environmentFilter1` it covers all. With `filterType` `include` it covers the ones listed, and otherwise all except those.
- **Connectors that nobody has classified** go to the default group of each policy. [`data/power-platform-connectors.json`](../../data/power-platform-connectors.json) has a recommended group for 128 connectors.
- **Fabric settings have groups.** `enabled` is true when a setting is on for one group only. Read `enabledSecurityGroups` and `excludedSecurityGroups` before you say "for the whole organization".

## PowerShell

```powershell
$adminClassify = {
    param($Response)
    $reason = "HTTP $($Response.StatusCode)"
    switch ($Response.StatusCode) {
        { $_ -in 401, 403 } { return New-ReadResult denied -Reason "$reason. The app is not registered for this admin API." }
        404 { return New-ReadResult absent -Reason $reason }
        default { return New-ReadResult failed -Reason $reason }
    }
}

function Read-PowerPlatform {
    param(
        [Parameter(Mandatory)][string]$Token,
        [Parameter(Mandatory)][ValidateSet('Environments', 'Policies', 'TenantSettings')][string]$What
    )
    $platform = 'https://api.bap.microsoft.com/providers/Microsoft.BusinessAppPlatform'
    if ($What -eq 'TenantSettings') {
        $send = { param($Uri) Invoke-RestRead -Uri $Uri -Authorization "Bearer $Token" -Method POST }
        return Read-OneObject -Send $send -Uri "$platform/listTenantSettings?api-version=2023-06-01" -Classify $adminClassify
    }
    $path = @{
        Environments = 'scopes/admin/environments?api-version=2023-06-01'
        Policies     = 'scopes/admin/apiPolicies?api-version=2016-11-01'
    }[$What]
    $send = { param($Uri) Invoke-RestRead -Uri $Uri -Authorization "Bearer $Token" }
    Read-AllPages -Send $send -Uri "$platform/$path" -NextLink nextLink -Classify $adminClassify
}

function Read-FabricTenantSetting {
    param([Parameter(Mandatory)][string]$Token)
    $uri = 'https://api.fabric.microsoft.com/v1/admin/tenantsettings'
    $send = { param($Uri) Invoke-RestRead -Uri $Uri -Authorization "Bearer $Token" }
    Read-AllPages -Send $send -Uri $uri -NextLink continuationUri -Classify $adminClassify
}
```

```powershell
# example
function Get-Token {
    param([string]$Scope)
    $body = @{ client_id = $clientId; client_secret = $clientSecret; grant_type = 'client_credentials'; scope = $Scope }
    (Invoke-RestMethod -Method POST -Uri "https://login.microsoftonline.com/$tenantId/oauth2/v2.0/token" -Body $body).access_token
}
$environments = Read-PowerPlatform -Token (Get-Token 'https://service.powerapps.com//.default') -What Environments
$fabric = Read-FabricTenantSetting -Token (Get-Token 'https://api.fabric.microsoft.com/.default')
if ($fabric.Outcome -eq 'ok') {
    $publish = $fabric.Items | Where-Object settingName -EQ 'PublishToWeb'
}
```

## Python

```python
BUSINESS_APP_PLATFORM = "https://api.bap.microsoft.com/providers/Microsoft.BusinessAppPlatform"
FABRIC_TENANT_SETTINGS = "https://api.fabric.microsoft.com/v1/admin/tenantsettings"


def admin_classify(response):
    reason = f"HTTP {response.status_code}"
    if response.status_code in (401, 403):
        return "denied", f"{reason}. The app is not registered for this admin API."
    return ("absent" if response.status_code == 404 else "failed"), reason


def read_environments(session):
    url = f"{BUSINESS_APP_PLATFORM}/scopes/admin/environments?api-version=2023-06-01"
    return read_pages(session, url, "nextLink", admin_classify)


def read_data_policies(session):
    url = f"{BUSINESS_APP_PLATFORM}/scopes/admin/apiPolicies?api-version=2016-11-01"
    return read_pages(session, url, "nextLink", admin_classify)


def read_tenant_settings(session):
    url = f"{BUSINESS_APP_PLATFORM}/listTenantSettings?api-version=2023-06-01"
    return read_object(session, url, admin_classify, method="POST")


def read_fabric_tenant_settings(session):
    return read_pages(session, FABRIC_TENANT_SETTINGS, "continuationUri", admin_classify)
```

```python
# example
import requests
from azure.identity import ClientSecretCredential

credential = ClientSecretCredential(tenant_id, client_id, client_secret)


def signed_in(scope):
    session = requests.Session()
    session.headers["Authorization"] = "Bearer " + credential.get_token(scope).token
    return session


environments = read_environments(signed_in("https://service.powerapps.com//.default"))
fabric = read_fabric_tenant_settings(signed_in("https://api.fabric.microsoft.com/.default"))
```

## Sources

- [Create a service principal with PowerShell](https://learn.microsoft.com/en-us/power-platform/admin/powershell-create-service-principal) and [the role preview](https://learn.microsoft.com/en-us/power-platform/admin/programmability-tutorial-rbac-role-assignment)
- [PowerShell for Power Apps](https://learn.microsoft.com/en-us/power-platform/admin/powerapps-powershell)
- [Service principals for the Fabric admin APIs](https://learn.microsoft.com/en-us/fabric/admin/enable-service-principal-admin-apis) and [List Tenant Settings](https://learn.microsoft.com/en-us/rest/api/fabric/admin/tenants/list-tenant-settings)
