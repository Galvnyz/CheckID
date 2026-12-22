# 2. Exchange Online PowerShell

[Back to the consumer guide](../CONSUMER-GUIDE.md)

Exchange Online PowerShell returns mail flow rules, connectors, mailbox settings, and the policies of Exchange Online Protection and Defender for Office 365. Microsoft Graph does not return these policies.

The module is `ExchangeOnlineManagement`. Version 3.10.0 and later need PowerShell 7.6. Versions 3.5.0 to 3.9.2 need 7.4. Every version also runs in Windows PowerShell 5.1.

## Sign in

App-only sign-in takes a certificate, never a client secret.

1. Give the app the **application** permission `Exchange.ManageAsApp` on **Office 365 Exchange Online**, with admin consent.
2. Give its service principal a Microsoft Entra role. **Global Reader** reads almost everything. Security Reader reads less.
3. Connect with `-AppId`, a certificate and `-Organization`, which is the tenant's first `.onmicrosoft.com` domain. A tenant ID does not work there.

`-CertificateThumbprint` works on Windows only. On Linux and macOS pass a file with `-CertificateFilePath`, or an object with `-Certificate`.

For less than Global Reader, register the service principal in Exchange with `New-ServicePrincipal` and add it to a custom role group. Use the object ID of the enterprise application there, not that of the app registration.

| Cloud | `-ExchangeEnvironmentName` |
|---|---|
| Commercial and GCC | `O365Default` |
| GCC High | `O365USGovGCCHigh` |
| DoD | `O365USGovDoD` |

**Seen in practice:** when a person signs in after `Connect-MgGraph` in the same window, the Windows sign-in broker can fail, because the two modules load different versions of it. `-DisableWAM` avoids that. App-only sign-in does not use the broker.

## Limits

Microsoft publishes no request limits for these cmdlets. What to plan for:

- The module repeats a request by itself after a short failure. A "server busy" error that still reaches you means wait and try again.
- A cmdlet stops after 15 minutes. **Seen in practice:** `Get-UnifiedGroup -IncludeAllProperties` can fail after four to five minutes on a tenant with many groups.
- A command for each mailbox is slow. Ten thousand mailboxes at half a second each take 80 minutes. Filter on the server instead, or use a list that covers all mailboxes in one call.
- Load only what you need with `-CommandName` and `-SkipLoadingFormatData`. It connects faster and uses less memory, which matters because connecting many times in one process leaks memory.

## Pages

The module follows pages for you, up to `-ResultSize`. The default is 1,000 results, and more than that gives only a warning. Always pass `-ResultSize Unlimited` to a cmdlet that has the parameter. Policy cmdlets such as `Get-HostedContentFilterPolicy` do not have it and return everything.

`Get-EXOMailbox` returns a small set of properties. A property that you did not ask for with `-Properties` or `-PropertySets` is empty, and that looks like "not set". Ask for each one that you score.

## Sessions

- `Get-ConnectionInformation` shows the open connections and whether the token is still valid.
- End with `Disconnect-ExchangeOnline -Confirm:$false`, also after an error. It closes Security & Compliance connections in the same process as well.

## What an error means

| What you see | Outcome |
|---|---|
| No output and no error | `ok`. The tenant has none. |
| The cmdlet is not recognized | `denied` or `unlicensed`. The module loads only the cmdlets that the account may run, and the ones for a missing plan are not there either. Check the plan: Safe Links and Safe Attachments need Defender for Office 365. |
| "couldn't be found" | `absent` |
| Access denied, or a role is missing | `denied` |
| "Server busy", throttled, or a timeout after the last retry | `failed` |

The cmdlets are functions in a module, so they ignore the `$ErrorActionPreference` of your script. Without `-ErrorAction Stop` a failed read writes an error, returns nothing, and looks like an empty tenant. `Read-Exchange` below catches that case too.

## Traps

- **A policy without a rule applies to nobody.** Read `Get-SafeLinksPolicy` together with `Get-SafeLinksRule`, and do the same for the other policy types. The default policy has no rule and applies to everyone who is left.
- **Preset policies** come from `Get-EOPProtectionPolicyRule` and `Get-ATPProtectionPolicyRule`, and they win over custom policies.
- **External forwarding is set in three places:** the remote domain, the outbound spam policy, and the mailbox.
- **Mail flow rules:** [`data/transport-rule-actions.json`](../../data/transport-rule-actions.json) says which actions need a look.

## PowerShell

```powershell
function Read-Exchange {
    # Runs a read and says what happened. Use it for Security & Compliance PowerShell too.
    param([Parameter(Mandatory)][scriptblock]$Command, [int]$MaxRetries = 3)
    for ($attempt = 0; ; $attempt++) {
        try {
            # 2>&1 also catches an error that did not stop the cmdlet.
            $output = @(& $Command 2>&1)
            $problem = $output | Where-Object { $_ -is [System.Management.Automation.ErrorRecord] } | Select-Object -First 1
            if (-not $problem) { return New-ReadResult ok -Items $output }
        }
        catch { $problem = $_ }

        $text = $problem.Exception.Message
        if ($problem.Exception -is [System.Management.Automation.CommandNotFoundException]) {
            return New-ReadResult denied -Reason "$($problem.Exception.CommandName) is not available: the role or the plan is missing."
        }
        if ($text -match 'couldn.t be found') { return New-ReadResult absent -Reason $text }
        if ($text -match 'access.{0,20}denied|unauthorized|forbidden|\b40[13]\b') { return New-ReadResult denied -Reason $text }
        $busy = $text -match 'throttl|too many|\b429\b|server.{0,10}busy|temporarily|time(d )?out'
        if (-not $busy -or $attempt -ge $MaxRetries) { return New-ReadResult failed -Reason $text }
        Start-Sleep -Seconds ([math]::Min(60, [math]::Pow(2, $attempt + 1)))
    }
}
```

```powershell
# example: read-exchange.ps1
$connection = @{
    AppId = $env:APP_ID; Organization = $env:ORGANIZATION; CertificateFilePath = $env:CERTIFICATE_PATH
    ShowBanner = $false; SkipLoadingFormatData = $true; ErrorAction = 'Stop'
    CommandName = 'Get-TransportRule', 'Get-HostedOutboundSpamFilterPolicy', 'Get-SafeLinksPolicy', 'Get-SafeLinksRule'
}
Connect-ExchangeOnline @connection
try {
    [ordered]@{
        transportRules    = Read-Exchange { Get-TransportRule -ResultSize Unlimited -ErrorAction Stop }
        outboundPolicies  = Read-Exchange { Get-HostedOutboundSpamFilterPolicy -ErrorAction Stop }
        safeLinksPolicies = Read-Exchange { Get-SafeLinksPolicy -ErrorAction Stop }
        safeLinksRules    = Read-Exchange { Get-SafeLinksRule -ErrorAction Stop }
    } | ConvertTo-Json -Depth 6 -EnumsAsStrings | Set-Content -Path $env:READ_OUTPUT -Encoding utf8
}
finally {
    Disconnect-ExchangeOnline -Confirm:$false
}
```

## Python

There is no Python library for these cmdlets. Run a PowerShell script, and let it write JSON to a file. Do not read the results from standard output, because the module writes messages there too.

```python
import json
import os
import subprocess
import tempfile
from pathlib import Path


def run_powershell(script, settings, timeout=1800):
    """Run a script that writes its results as JSON to $env:READ_OUTPUT.

    Returns one ReadResult for each name, or a single failed one under "error".
    """
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "result.json"
        run = subprocess.run(
            ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(script)],
            env={**os.environ, **settings, "READ_OUTPUT": str(output)},
            capture_output=True, text=True, timeout=timeout,
        )
        if run.returncode != 0 or not output.exists():
            lines = run.stderr.strip().splitlines() or ["The script wrote no results."]
            return {"error": ReadResult("failed", reason=lines[0])}
        results = json.loads(output.read_text(encoding="utf-8-sig"))
    return {
        name: ReadResult(result["Outcome"], result["Items"], result["Reason"])
        for name, result in results.items()
    }
```

```python
# example
exchange = run_powershell("read-exchange.ps1", {
    "APP_ID": client_id, "ORGANIZATION": organization, "CERTIFICATE_PATH": certificate_path,
})
rules = exchange.get("transportRules", exchange.get("error"))
```

Settings go in as environment variables. Never build the script text from values that you read elsewhere.

Microsoft also offers the [Exchange Online Admin API](https://learn.microsoft.com/en-us/exchange/reference/admin-api-overview), which works from any language. It covers six areas, such as accepted domains and mailbox delegates, and none of the protection policies, so it does not replace the module.

## Sources

- [App-only sign-in](https://learn.microsoft.com/en-us/powershell/exchange/app-only-auth-powershell-v2)
- [About the module](https://learn.microsoft.com/en-us/powershell/exchange/exchange-online-powershell-v2)
- [Connect-ExchangeOnline](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/connect-exchangeonline) and [Disconnect-ExchangeOnline](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/disconnect-exchangeonline)
