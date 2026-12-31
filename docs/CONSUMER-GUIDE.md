# Consumer guide: reading a tenant

> **Audience:** people who write a tool that reads a Microsoft 365 tenant and scores it with CheckID, such as M365-Assess or Az-Assess.

`data/registry.json` says what to check. It does not say how to read the setting, because the settings live behind several services that each sign in, page and fail in their own way. This guide describes those services once, so each tool does not have to learn them again.

The facts come from Microsoft Learn, last checked on 2026-12-22, and from running M365-Assess against real tenants. A line that starts with **Seen in practice** comes from those runs and is not in Microsoft's documentation.

## The five ways to read

| | Page | Holds | App-only sign-in |
|---|---|---|---|
| 1 | [Microsoft Graph](consumer-guide/01-microsoft-graph.md) | Users, roles, Conditional Access, apps, Intune, some SharePoint settings | Yes, secret or certificate |
| 2 | [Exchange Online PowerShell](consumer-guide/02-exchange-online-powershell.md) | Mail flow, mailboxes, anti-spam, anti-phishing, Safe Links, Safe Attachments, audit switch | Yes, certificate only |
| 3 | [Security & Compliance PowerShell](consumer-guide/03-security-compliance-powershell.md) | Data loss prevention, sensitivity labels, retention, alert policies | Yes, certificate only |
| 4 | [Defender for Cloud Apps API](consumer-guide/04-mdca-rest-api.md) | Activities, alerts, entities, files, IP ranges | Yes, secret or certificate, or an API token |
| 5 | [Power Platform and Fabric admin APIs](consumer-guide/05-power-platform-admin.md) | Environments, data policies, tenant isolation, Power BI tenant settings | Yes, after an admin registers the app |

### Which one to use

1. Use Microsoft Graph v1.0 when it returns the setting. One sign-in covers most checks, and it works from any language.
2. Use the PowerShell module when Graph does not return the setting, or returns only part of it. Most Exchange, Defender for Office 365 and Purview settings are in this group.
3. Use Graph beta only when nothing else returns the setting. Microsoft can change beta without notice, so test that each field you need is present, and report the check as not collected when it isn't.
4. When no documented interface returns the setting, report the check as a manual review. Do not call the private endpoints that an admin portal uses.

The "Detection method appendix" of each [domain audit](audits/) lists the endpoints and cmdlets for its checks.

### Teams and SharePoint modules

Two audits also need a module that is not one of the five.

- **Microsoft Teams PowerShell** returns the meeting, messaging, app and federation policies. App-only sign-in takes a certificate or two access tokens, not a client secret. The app needs `Organization.Read.All` and a Microsoft Entra role such as Global Reader or Teams Administrator. See [Microsoft Learn](https://learn.microsoft.com/en-us/microsoftteams/teams-powershell-application-authentication).
- **SharePoint Online PowerShell** returns every tenant setting through `Get-SPOTenant`. Graph returns a part of them at `/admin/sharepoint/settings` with `SharePointTenantSettings.Read.All`, which is often enough.

The rules below apply to both.

## Report what happened, not only what you found

The most expensive mistake is to treat a failed read as an answer. If a permission is missing and the tool sees an empty list, it can report "no risky apps found" for a tenant that it never looked at. Every read therefore has one of five outcomes:

| Outcome | Meaning | What the check should say |
|---|---|---|
| `ok` | The read finished, on every page. The list can be empty, and that is an answer. | Score it: Pass, Fail or Warning |
| `absent` | The object is not there, such as a role that nobody turned on. | Depends on the check. Decide it for each one. |
| `denied` | The sign-in worked, but this identity may not read it. | Not collected. Name the missing permission or role. |
| `unlicensed` | The tenant does not have the plan for this feature. | Not licensed. It is not a failure of the tenant. |
| `failed` | Throttled past the last retry, timed out, or stopped on a later page. | Not collected. Give the reason. |

Four rules follow from this:

- **Never score part of a list.** If page 7 of 12 fails, throw away the first six. A check such as "no app has this permission" is wrong when it saw half of the apps.
- **Never turn a missing field into `false`.** A setting that is absent from the response is unknown, not off.
- **Check the plan before you blame a permission.** Several services answer "no license" and "no permission" with the same HTTP 403. Read `/subscribedSkus` once at the start. [`data/sku-feature-map.json`](../data/sku-feature-map.json) lists which plans carry which feature.
- **Keep the reason.** The person who reads the report needs to know which role to add.

## Shared code

The pages build on these helpers. They cover the parts that every HTTP service shares: waiting when it is busy, following pages, and refusing to return part of a list. The tests in `tests/consumer-guide.Tests.ps1` and `tests/test_consumer_guide.py` run the code in this guide against stand-in services.

### Python

```python
import random
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit

BUSY = {429, 502, 503, 504}


@dataclass
class ReadResult:
    outcome: str                       # ok, absent, denied, unlicensed or failed
    items: list = field(default_factory=list)
    reason: str = ""


def retry_delay(response, attempt):
    """Seconds to wait: what the service asks for, or 2, 4, 8, 16... plus a random part."""
    asked = response.headers.get("Retry-After", "")
    if asked.isdigit() and int(asked) > 0:
        return int(asked)
    return min(60, 2 ** (attempt + 1)) + random.random()


def send_read(session, method, url, max_retries=4, **kwargs):
    """Send one request. Wait and repeat while the service is busy."""
    for attempt in range(max_retries + 1):
        response = session.request(method, url, timeout=100, **kwargs)
        if response.status_code not in BUSY or attempt == max_retries:
            return response
        time.sleep(retry_delay(response, attempt))


def read_object(session, url, classify, method="GET"):
    """Read one object, such as a policy that every tenant has exactly once."""
    response = send_read(session, method, url)
    if response.status_code >= 400:
        outcome, reason = classify(response)
        return ReadResult(outcome, reason=reason)
    body = response.json()
    return ReadResult("ok", [] if body is None else [body])


def read_pages(session, url, next_link, classify, max_pages=1000):
    """Read every page of a list. Returns all of it, or none of it."""
    host = urlsplit(url).netloc
    items = []
    for _ in range(max_pages):
        response = send_read(session, "GET", url)
        if response.status_code >= 400:
            outcome, reason = classify(response)
            return ReadResult(outcome, reason=reason)
        body = response.json()
        if not isinstance(body.get("value"), list):
            return ReadResult("failed", reason="The response has no list in it.")
        items.extend(body["value"])
        url = body.get(next_link)
        if not url:
            return ReadResult("ok", items)
        if urlsplit(url).netloc != host:   # the token must not go to another host
            return ReadResult("failed", reason="The next page is on another host.")
    return ReadResult("failed", reason=f"More than {max_pages} pages.")
```

`session` is a `requests.Session` that already has the `Authorization` header.

### PowerShell

These need PowerShell 7.

```powershell
function New-ReadResult {
    param([string]$Outcome, [object[]]$Items = @(), [string]$Reason = '')
    [pscustomobject]@{ Outcome = $Outcome; Items = $Items; Reason = $Reason }
}

function Send-ReadRequest {
    # Runs $Send, which returns StatusCode, Headers and Body. Waits and repeats while the service is busy.
    param([Parameter(Mandatory)][scriptblock]$Send, [Parameter(Mandatory)][string]$Uri, [int]$MaxRetries = 4)
    for ($attempt = 0; ; $attempt++) {
        $response = & $Send $Uri
        if ($response.StatusCode -notin 429, 502, 503, 504 -or $attempt -ge $MaxRetries) { return $response }
        $wait = 0
        [void][int]::TryParse("$($response.Headers.'Retry-After')", [ref]$wait)
        if ($wait -le 0) { $wait = [math]::Min(60, [math]::Pow(2, $attempt + 1)) + (Get-Random -Maximum 1.0) }
        Start-Sleep -Seconds $wait
    }
}

function Read-OneObject {
    # Reads one object, such as a policy that every tenant has exactly once.
    param(
        [Parameter(Mandatory)][scriptblock]$Send,
        [Parameter(Mandatory)][string]$Uri,
        [Parameter(Mandatory)][scriptblock]$Classify
    )
    $response = Send-ReadRequest -Send $Send -Uri $Uri
    if ($response.StatusCode -ge 400) { return & $Classify $response }
    New-ReadResult ok -Items @($response.Body | Where-Object { $null -ne $_ })
}

function Read-AllPages {
    # Reads every page of a list. Returns all of it, or none of it.
    param(
        [Parameter(Mandatory)][scriptblock]$Send,
        [Parameter(Mandatory)][string]$Uri,
        [Parameter(Mandatory)][string]$NextLink,
        [Parameter(Mandatory)][scriptblock]$Classify,
        [int]$MaxPages = 1000
    )
    $hostName = ([uri]$Uri).Host
    $items = [System.Collections.Generic.List[object]]::new()
    for ($page = 1; $page -le $MaxPages; $page++) {
        $response = Send-ReadRequest -Send $Send -Uri $Uri
        if ($response.StatusCode -ge 400) { return & $Classify $response }
        if ($response.Body.value -isnot [array]) { return New-ReadResult failed -Reason 'The response has no list in it.' }
        $items.AddRange($response.Body.value)
        $Uri = $response.Body.$NextLink
        if (-not $Uri) { return New-ReadResult ok -Items $items.ToArray() }
        # The token must not go to another host.
        if (([uri]$Uri).Host -ne $hostName) { return New-ReadResult failed -Reason 'The next page is on another host.' }
    }
    New-ReadResult failed -Reason "More than $MaxPages pages."
}

function Invoke-RestRead {
    # Sends one request to a REST service. Call it from a $Send block.
    param(
        [Parameter(Mandatory)][string]$Uri,
        [Parameter(Mandatory)][string]$Authorization,
        [string]$Method = 'GET',
        [string]$Body
    )
    $request = @{
        Uri = $Uri; Method = $Method; SkipHttpErrorCheck = $true
        Headers = @{ Authorization = $Authorization; Accept = 'application/json' }
    }
    if ($Body) { $request += @{ Body = $Body; ContentType = 'application/json' } }
    $reply = Invoke-WebRequest @request
    $answer = try { $reply.Content | ConvertFrom-Json } catch { $null }
    [pscustomobject]@{ StatusCode = [int]$reply.StatusCode; Headers = $reply.Headers; Body = $answer }
}
```

## Notice when CheckID changes

The registry can lose or rename a check that your tool uses. The [contract gate](consumer-guide/contract-gate.md) finds that in your own CI, before you merge the new registry.

## Rules for all five

**Access.** Use an app registration with a certificate, and give it read permissions only. A person's sign-in needs a browser, ends when their session does, and can read more than the report needs. Global Reader covers most of the role-based reads.

**App-only and delegated results differ.** A person's result is limited to what that person may see. An app can also be refused where an administrator is not. Test each read with both kinds of sign-in if you support both, and record which one a report used.

**Read once.** Several checks need the same list. Read users, role assignments, Conditional Access policies and service principals once for each run, keep them in memory, and give them to every check. Keep them apart for each tenant, and do not keep them after the run: the point of a report is the state on that day.

**Reads can be repeated, sessions cannot.** Every read in this guide is safe to repeat. A Graph or REST token lasts about an hour, so get a new one when it is near its end. A PowerShell session can drop in the middle of a run. Connect again, then repeat the whole read and not only the rest of it.

**Run services side by side, not one service in parallel.** Each service has its own limit, so reading Graph and Exchange at the same time is a clean gain. More workers on one service only reach its limit sooner. **Seen in practice:** separate processes for Graph, Exchange and Purview cut a run on a large tenant from 24 minutes to 8 without any throttling. Modules that share sign-in libraries also conflict less in separate processes.

**Leave no trace.** Ask for read permissions, call no cmdlet that changes a setting, and disconnect at the end.

## Feedback

When a page is wrong or misses a trap that you found, [open an issue](https://github.com/Galvnyz/CheckID/issues). Leave out tenant names, domains and IDs.
