<#
    Rules for remediation.portal: ADR 0002 (portal names and Entra menu nodes)
    and docs/SCHEMA-MIGRATION-3.x.md (Learn links and path age).
#>
Describe 'Portal paths' {

    BeforeAll {
        $repoRoot = (Resolve-Path "$PSScriptRoot/..").Path
        $registry = Get-Content (Join-Path $repoRoot 'data/registry.json') -Raw | ConvertFrom-Json
        $scfSource = Get-Content (Join-Path $repoRoot 'data/scf-check-mapping.json') -Raw | ConvertFrom-Json

        $script:portals = foreach ($check in $registry.checks) {
            if ($check.remediation.PSObject.Properties['portal']) {
                [PSCustomObject]@{
                    CheckId = $check.checkId
                    Portal  = $check.remediation.portal
                    Nodes   = @($check.remediation.portal.path -split ' > ')
                }
            }
        }
        $script:m365Ids = [System.Collections.Generic.HashSet[string]]::new([string[]]$scfSource.checks.checkId)

        # Canonical names, one per portal. Extend this list and ADR 0002 together.
        $script:portalNames = @(
            'Microsoft Entra admin center', 'Microsoft 365 admin center', 'Exchange admin center',
            'Microsoft Defender portal', 'Microsoft Purview portal', 'Microsoft Intune admin center',
            'SharePoint admin center', 'Teams admin center', 'Fabric admin portal',
            'Power Platform admin center', 'Microsoft 365 Apps admin center', 'Copilot Service admin center',
            'Azure Portal', 'Azure portal', 'GPMC'
        )
        $script:entraNodes = @(
            'Entra ID', 'ID Protection', 'ID Governance', 'Verified ID', 'Global Secure Access', 'Settings'
        )
    }

    It 'Finds portal paths to check' {
        $portals.Count | Should -BeGreaterThan 500
    }

    It 'Every path starts with a known portal name' {
        $bad = @($portals | Where-Object { ($_.Nodes[0] -replace '^GPMC:.*', 'GPMC') -cnotin $portalNames })
        ($bad | ForEach-Object { "$($_.CheckId): $($_.Portal.path)" }) -join "`n" | Should -BeNullOrEmpty
    }

    It 'Every Entra path continues with a current top-level menu node' {
        # Catches the retired "Protection >", "Security >" and "Users >" parents (#362).
        $bad = @($portals | Where-Object {
                $_.Nodes[0] -eq 'Microsoft Entra admin center' -and $_.Nodes[1] -cnotin $entraNodes
            })
        ($bad | ForEach-Object { "$($_.CheckId): $($_.Portal.path)" }) -join "`n" | Should -BeNullOrEmpty
    }

    It 'No path uses a retired product name' {
        # Group Policy settings and Azure resource blades are left out: they still use the old name.
        $bad = @($portals | Where-Object {
                $_.Nodes[0] -notmatch '^(GPMC|Azure Portal)' -and
                $_.Portal.path -match 'Azure AD\b|Azure Active Directory|Microsoft 365 Defender|compliance center'
            })
        ($bad | ForEach-Object { "$($_.CheckId): $($_.Portal.path)" }) -join "`n" | Should -BeNullOrEmpty
    }

    It 'steps[] matches path on every checked path' {
        $bad = @($portals | Where-Object {
                $_.Portal.PSObject.Properties['pathAsOfVersion'] -and
                ($_.Portal.steps -join ' > ') -cne $_.Portal.path
            })
        $bad.CheckId -join ', ' | Should -BeNullOrEmpty
    }

    It 'Every Microsoft 365 path says when it was checked' {
        $bad = @($portals | Where-Object {
                $m365Ids.Contains($_.CheckId) -and
                -not ($_.Portal.PSObject.Properties['pathAsOfVersion'] -and $_.Portal.PSObject.Properties['pathStaleness'])
            })
        $bad.CheckId -join ', ' | Should -BeNullOrEmpty
    }

    It 'Every Microsoft 365 path has a Microsoft Learn link' {
        # Sway is documented on support.microsoft.com only.
        $withoutLearnPage = @('SPO-SWAY-001')
        $bad = @($portals | Where-Object {
                $m365Ids.Contains($_.CheckId) -and $_.CheckId -notin $withoutLearnPage -and
                -not $_.Portal.PSObject.Properties['learnUrl']
            })
        $bad.CheckId -join ', ' | Should -BeNullOrEmpty
    }
}

Describe 'Remediation notes' {

    It 'Have no gap where a menu path was removed' {
        $registry = Get-Content "$PSScriptRoot/../data/registry.json" -Raw | ConvertFrom-Json
        $bad = @($registry.checks | Where-Object {
                $_.remediation.PSObject.Properties['notes'] -and
                $_.remediation.notes -match '\. \. |(^|\s)(in|via|to)\.?$'
            })
        $bad.checkId -join ', ' | Should -BeNullOrEmpty
    }
}
