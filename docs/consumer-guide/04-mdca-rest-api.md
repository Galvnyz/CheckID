# 4. Defender for Cloud Apps API

[Back to the consumer guide](../CONSUMER-GUIDE.md)

Microsoft Defender for Cloud Apps has its own REST API, with its own address for each tenant. It returns what the product has recorded. It does not return most of how the product is set up.

## What it can and cannot tell you

| Documented resource | Path |
|---|---|
| Activities | `/api/v1/activities/` |
| Alerts | `/api/v1/alerts/` |
| Entities (users and accounts) | `/api/v1/entities/` |
| Files | `/api/v1/files/` |
| IP address ranges | `/api/subnet/` |

There is no documented call for policies, app connectors, log collectors, or whether an app is sanctioned. Checks on those settings are manual reviews: say in the report where to look in the Defender portal.

Some neighbors of the product are in Microsoft Graph:

| To read | Call | Permission |
|---|---|---|
| Whether Cloud Discovery receives data, and which apps it found | `GET /beta/security/dataDiscovery/cloudAppDiscovery/uploadedStreams` | `CloudApp-Discovery.Read.All` |
| Conditional Access policies that send sessions to Defender for Cloud Apps | `GET /v1.0/identity/conditionalAccess/policies`, field `sessionControls.cloudAppSecurity` | `Policy.Read.All` |
| Alerts, together with those of the other Defender products | `GET /v1.0/security/alerts_v2` | `SecurityAlert.Read.All` |

If one of these answers the check, use Graph and skip this API.

## Find the address

The address holds the tenant's name and region, such as `https://<tenant>.<region>.portal.cloudappsecurity.com/api`. An administrator finds it in the Microsoft Defender portal under **Settings** > **Cloud Apps** > **System** > **About**. Ask for it as a setting of your tool. Do not guess it from the tenant's domain.

## Sign in

**With an app registration.** Use this one.

1. Under **API permissions** > **APIs my organization uses**, search for **Microsoft Cloud App Security**, the old name.
2. Add the **application** permission `Investigation.Read` for activities, alerts and entities, or `Settings.Read` for IP ranges only. Grant admin consent.
3. Get a token for the scope `05a65629-4c1b-48c1-a78b-804c4abdd4af/.default` and send it as `Authorization: Bearer <token>`. It lasts one hour.

**With an API token**, the older way. An administrator creates one under **Settings** > **Cloud Apps** > **System** > **API tokens**, and you send it as `Authorization: Token <token>`. It has the rights of the person who created it, and Microsoft documents no end date for it. When you have to use one:

- have an account with a read-only role create it, not a Global Administrator,
- keep it in a secret store, never in a settings file,
- replace it on a schedule: create the new one, switch the tool over, then revoke the old one,
- revoke it when the person leaves.

## Limits

30 requests a minute for the whole tenant, shared with every other tool that calls this API. Send one request every two seconds. On HTTP 429, wait and repeat.

At 100 records a page that is 3,000 records a minute, so always filter. An assessment needs "alerts that are open" or "activities of the last seven days", never everything.

## Pages

- Send `skip` and `limit` in the request. `limit` is 100 at most, and also 100 when you leave it out.
- The records are in `data`. `hasNext` says whether there are more.
- `total` is an estimate. Do not stop when you reach it.
- Records arrive while you read, which moves the pages. Filter on a period that has ended, and drop records with an `_id` that you already have.

## What an error means

| Answer | Outcome |
|---|---|
| 200 with an empty `data` | `ok` |
| 401 | `denied`. The token is revoked or expired, or was sent with the wrong word: `Token` for an API token, `Bearer` for an app. |
| 403 | `denied`, or `unlicensed` when the tenant does not have the plan |
| The host name does not exist | `failed`. The address is wrong. |
| 429, 502, 503, 504 after the last retry | `failed` |

Look for the service plan `ADALLOM_S_STANDALONE` in `/subscribedSkus` before you start. `ADALLOM_S_DISCOVERY` alone is Cloud Discovery without the rest of the product.

## PowerShell

```powershell
function Read-CloudApps {
    # Reads one resource, such as 'v1/alerts/'. $Authorization is 'Bearer ...' or 'Token ...'.
    param(
        [Parameter(Mandatory)][string]$ApiUrl,
        [Parameter(Mandatory)][string]$Authorization,
        [Parameter(Mandatory)][string]$Resource,
        [hashtable]$Filters = @{},
        [int]$MaxPages = 200,
        [double]$SecondsBetweenPages = 2
    )
    $records = [ordered]@{}
    for ($page = 0; $page -lt $MaxPages; $page++) {
        $query = @{ filters = $Filters; skip = $page * 100; limit = 100 } | ConvertTo-Json -Depth 6
        $send = { param($Uri) Invoke-RestRead -Uri $Uri -Authorization $Authorization -Method POST -Body $query }
        $response = Send-ReadRequest -Send $send -Uri "$($ApiUrl.TrimEnd('/'))/$Resource"
        if ($response.StatusCode -ge 400) {
            $outcome = if ($response.StatusCode -in 401, 403) { 'denied' } else { 'failed' }
            return New-ReadResult $outcome -Reason "HTTP $($response.StatusCode)"
        }
        if ($response.Body.data -isnot [array]) { return New-ReadResult failed -Reason 'The response has no records in it.' }
        foreach ($record in $response.Body.data) { $records["$($record._id)"] = $record }
        if (-not $response.Body.hasNext) { return New-ReadResult ok -Items @($records.Values) }
        Start-Sleep -Seconds $SecondsBetweenPages
    }
    New-ReadResult failed -Reason "More than $MaxPages pages. Use a narrower filter."
}
```

```powershell
# example
$body = @{
    client_id = $clientId; client_secret = $clientSecret; grant_type = 'client_credentials'
    scope = '05a65629-4c1b-48c1-a78b-804c4abdd4af/.default'
}
$token = (Invoke-RestMethod -Method POST -Uri "https://login.microsoftonline.com/$tenantId/oauth2/v2.0/token" -Body $body).access_token
$ranges = Read-CloudApps -ApiUrl $apiUrl -Authorization "Bearer $token" -Resource 'subnet/'
```

## Python

```python
def read_cloud_apps(session, api_url, resource, filters=None, max_pages=200, seconds_between_pages=2):
    """Read one resource, such as "v1/alerts/"."""
    records = {}
    for page in range(max_pages):
        query = {"filters": filters or {}, "skip": page * 100, "limit": 100}
        response = send_read(session, "POST", f"{api_url.rstrip('/')}/{resource}", json=query)
        if response.status_code >= 400:
            outcome = "denied" if response.status_code in (401, 403) else "failed"
            return ReadResult(outcome, reason=f"HTTP {response.status_code}")
        body = response.json()
        if not isinstance(body.get("data"), list):
            return ReadResult("failed", reason="The response has no records in it.")
        records.update({record["_id"]: record for record in body["data"]})
        if not body.get("hasNext"):
            return ReadResult("ok", list(records.values()))
        time.sleep(seconds_between_pages)
    return ReadResult("failed", reason=f"More than {max_pages} pages. Use a narrower filter.")
```

```python
# example
import requests
from azure.identity import ClientSecretCredential

credential = ClientSecretCredential(tenant_id, client_id, client_secret)
session = requests.Session()
session.headers["Authorization"] = (
    "Bearer " + credential.get_token("05a65629-4c1b-48c1-a78b-804c4abdd4af/.default").token
)
ranges = read_cloud_apps(session, api_url, "subnet/")
```

## Sources

- [REST API](https://learn.microsoft.com/en-us/defender-cloud-apps/api-introduction)
- [Sign in with an app](https://learn.microsoft.com/en-us/defender-cloud-apps/api-authentication-application) and [API tokens](https://learn.microsoft.com/en-us/defender-cloud-apps/api-tokens-legacy)
- [Discovered apps in Microsoft Graph](https://learn.microsoft.com/en-us/defender-cloud-apps/discovered-apps-api-graph)
