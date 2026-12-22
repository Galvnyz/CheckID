<#
    Rules from docs/CHECKID-NAMESPACES.md: deprecated checks point at a current
    check that carries their benchmark mappings (#387), and Microsoft Entra
    settings do not live in AZ-IDENTITY-* without a reason (#386).
#>
Describe 'Check ID namespaces' {

    BeforeAll {
        $repoRoot = (Resolve-Path "$PSScriptRoot/..").Path
        $script:checks = (Get-Content (Join-Path $repoRoot 'data/registry.json') -Raw | ConvertFrom-Json).checks
        $script:doc = Get-Content (Join-Path $repoRoot 'docs/CHECKID-NAMESPACES.md') -Raw
        $script:byId = @{}
        foreach ($check in $checks) { $byId[$check.checkId] = $check }
        $script:deprecated = @($checks | Where-Object { $_.PSObject.Properties['deprecatedFor'] })

        function script:Get-ControlId {
            param([object]$Check, [string]$Framework)
            $entry = $Check.frameworks.PSObject.Properties[$Framework]
            if ($entry) { @($entry.Value.controlId -split ';' | Where-Object { $_ }) }
        }
    }

    It 'Has deprecated checks to test' {
        $deprecated.Count | Should -BeGreaterThan 0
    }

    It 'Every deprecatedFor names a current check' {
        $bad = foreach ($check in $deprecated) {
            $target = $byId[$check.deprecatedFor]
            if (-not $target) { "$($check.checkId) -> $($check.deprecatedFor) does not exist" }
            elseif ($target.PSObject.Properties['deprecatedFor']) { "$($check.checkId) -> $($check.deprecatedFor) is deprecated too" }
        }
        $bad -join "`n" | Should -BeNullOrEmpty
    }

    It 'The current check carries the benchmark mappings of the check it replaces' {
        $bad = foreach ($check in $deprecated) {
            foreach ($framework in 'cis-m365-v6', 'cis-m365-v7', 'cis-power-platform-v1', 'cisa-scuba', 'stig', 'eidsca') {
                $kept = Get-ControlId $byId[$check.deprecatedFor] $framework
                foreach ($id in Get-ControlId $check $framework) {
                    if ($id -notin $kept) { "$($check.checkId) -> $($check.deprecatedFor): $framework $id is missing" }
                }
            }
        }
        $bad -join "`n" | Should -BeNullOrEmpty
    }

    It 'Every deprecated check is listed in CHECKID-NAMESPACES.md with its replacement' {
        $bad = $deprecated | Where-Object { -not $doc.Contains("| ``$($_.checkId)`` | ``$($_.deprecatedFor)`` |") }
        $bad.checkId -join ', ' | Should -BeNullOrEmpty
    }

    It 'Retired prefixes have no current checks: <_>' -ForEach 'PBI-', 'ENTRA-CA-SESSIONFREQ-', 'EXO-DKIM-', 'EXO-ANTIPHISH-', 'EXO-ANTISPAM-', 'EXO-MALWARE-' {
        $prefix = $_
        $bad = $checks | Where-Object { $_.checkId.StartsWith($prefix) -and -not $_.PSObject.Properties['deprecatedFor'] }
        $bad.checkId -join ', ' | Should -BeNullOrEmpty
    }

    It 'COMPLIANCE-* gets no new checks' {
        $known = 'COMPLIANCE-ALERTPOLICY-001', 'COMPLIANCE-AUDIT-001', 'COMPLIANCE-COMMS-001', 'COMPLIANCE-DLP-001',
            'COMPLIANCE-DLP-002', 'COMPLIANCE-DLP-003', 'COMPLIANCE-LABELS-001', 'COMPLIANCE-LABELS-002'
        $new = $checks.checkId | Where-Object { $_ -like 'COMPLIANCE-*' -and $_ -notin $known }
        $new -join ', ' | Should -BeNullOrEmpty -Because 'new Purview checks use PURVIEW-*'
    }

    It 'AZ-IDENTITY-* checks for Microsoft Entra settings are deprecated or explained' {
        # The reason for each is in docs/CHECKID-NAMESPACES.md.
        $noReplacementYet = 'AZ-IDENTITY-003', 'AZ-IDENTITY-022', 'AZ-IDENTITY-028', 'AZ-IDENTITY-031',
            'AZ-IDENTITY-037', 'AZ-IDENTITY-038', 'AZ-IDENTITY-045', 'AZ-IDENTITY-046'
        $bad = $checks | Where-Object {
            $_.checkId -like 'AZ-IDENTITY-*' -and
            $_.checkId -notin $noReplacementYet -and
            -not $_.PSObject.Properties['deprecatedFor'] -and
            ("$($_.remediation.portal.path)" -like 'Microsoft Entra admin center*' -or
                "$($_.remediation.graph.endpoint)" -match '/(policies|identity|users|groups|directoryRoles|roleManagement/directory|servicePrincipals|applications)\b')
        }
        $bad.checkId -join ', ' | Should -BeNullOrEmpty
    }
}

Describe 'Get-CheckRegistry -ExcludeDeprecated' {

    BeforeAll {
        Import-Module "$PSScriptRoot/../CheckID.psd1" -Force
    }

    AfterAll {
        Remove-Module CheckID -ErrorAction SilentlyContinue
    }

    It 'Returns only current checks' {
        $all = Get-CheckRegistry
        $current = Get-CheckRegistry -ExcludeDeprecated
        $current.Count | Should -BeLessThan $all.Count
        $current | Where-Object { $_.PSObject.Properties['deprecatedFor'] } | Should -BeNullOrEmpty
    }

    It 'Leaves the cached registry complete' {
        $null = Get-CheckRegistry -ExcludeDeprecated
        (Get-CheckRegistry).checkId | Should -Contain 'PBI-PUBLISH-001'
        (Get-CheckById 'PBI-PUBLISH-001').deprecatedFor | Should -Be 'POWERBI-SHARING-001'
    }
}
