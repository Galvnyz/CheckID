<#
.SYNOPSIS
    Compares the baseline rule catalogs with the Intune Settings Catalog.
.DESCRIPTION
    Every rule in data/baselines/ names a settingDefinitionId and, for choices, the
    options that pass. Microsoft publishes the real definitions only through Graph, so
    this script downloads them and reports each ID or option that does not exist.

    Read-only. The definitions are the same in every tenant and hold no tenant data.
    Connect first: Connect-MgGraph -Scopes DeviceManagementConfiguration.Read.All
.PARAMETER Find
    Texts to look up in the setting IDs instead of checking the catalogs. Prints each
    match with its options, for filling in scripts/cis-intune-overrides.json.
.PARAMETER CachePath
    File that keeps the downloaded definitions between runs.
.EXAMPLE
    ./scripts/Test-BaselineSettingId.ps1
.EXAMPLE
    ./scripts/Test-BaselineSettingId.ps1 -Find processisolationenabled, disableallactivex
#>
[CmdletBinding()]
param(
    [string[]]$Find,
    [string]$CachePath = (Join-Path ([System.IO.Path]::GetTempPath()) 'intune-setting-definitions.json')
)

$ErrorActionPreference = 'Stop'

function Get-SettingDefinition {
    param([string]$CachePath)

    if (Test-Path $CachePath) {
        Write-Host "Using cached definitions: $CachePath"
        return Get-Content -Path $CachePath -Raw | ConvertFrom-Json -AsHashtable
    }
    $definitions = @{}
    $uri = '/beta/deviceManagement/configurationSettings'
    while ($uri) {
        $page = Invoke-MgGraphRequest -Method GET -Uri $uri -OutputType HashTable
        foreach ($d in $page.value) {
            $definitions[$d.id] = @{
                type    = ([string]$d.'@odata.type' -split 'deviceManagementConfiguration')[-1]
                name    = $d.displayName
                options = @($d.options | Where-Object { $_ } | ForEach-Object { $_.itemId })
            }
        }
        Write-Progress -Activity 'Reading setting definitions' -Status "$($definitions.Count) read"
        $uri = $page.'@odata.nextLink'
    }
    $definitions | ConvertTo-Json -Depth 5 -Compress | Set-Content -Path $CachePath -Encoding utf8
    return $definitions
}

$definitions = Get-SettingDefinition -CachePath $CachePath
Write-Host "$($definitions.Count) setting definitions"

if ($Find) {
    foreach ($text in $Find) {
        Write-Host "`n== $text"
        $definitions.Keys | Where-Object { $_ -like "*$text*" } | Sort-Object | Select-Object -First 25 | ForEach-Object {
            $options = $definitions[$_].options | ForEach-Object { $_ -replace '^.*_', '' }
            Write-Host "$_ [$($definitions[$_].type)] $($definitions[$_].name) $(if ($options) { "options: $($options -join ', ')" })"
        }
    }
    return
}

$problems = 0
foreach ($file in Get-ChildItem -Path (Join-Path $PSScriptRoot '..' 'data' 'baselines') -Filter '*.json') {
    $rules = (Get-Content -Path $file.FullName -Raw | ConvertFrom-Json).rules | Where-Object evaluation -EQ 'settingsCatalog'
    Write-Host "`n$($file.BaseName): $(@($rules).Count) rules"
    foreach ($rule in $rules) {
        $ids = @($rule.settingDefinitionId) + @($rule.PSObject.Properties['alternateSettingDefinitionIds'].Value) | Where-Object { $_ }
        foreach ($id in $ids) {
            if (-not $definitions.ContainsKey($id)) {
                $problems++
                $last = ($id -split '_')[-1]
                $similar = @($definitions.Keys | Where-Object { ($_ -split '_')[-1] -eq $last } | Select-Object -First 5)
                Write-Host "  $($rule.controlId) MISSING $id$(if ($similar) { " | similar: $($similar -join ' ; ')" })"
                continue
            }
            if ($rule.valueType -ne 'choice') { continue }
            foreach ($value in $rule.test.values) {
                if ("${id}_$value" -notin $definitions[$id].options) {
                    $problems++
                    $options = $definitions[$id].options | ForEach-Object { $_.Substring([Math]::Min($id.Length + 1, $_.Length)) }
                    Write-Host "  $($rule.controlId) NO OPTION '$value' in $id | options: $($options -join ', ')"
                }
            }
        }
    }
}
Write-Host "`n$problems problem(s)"
if ($problems) { exit 1 }
