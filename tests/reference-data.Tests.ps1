# Content rules for the reference data files. The shape is checked by
# scripts/Build-ReferenceData.py --check, which the first test runs.
BeforeDiscovery {
    $files = @(
        @{ File = 'microsoft-first-party-appids' }
        @{ File = 'power-platform-connectors' }
        @{ File = 'role-tiers' }
        @{ File = 'transport-rule-actions' }
    )
}

Describe 'Reference data' {
    BeforeAll {
        $projectRoot = Split-Path -Parent $PSScriptRoot
        $dataRoot = Join-Path $projectRoot 'data'
        $python = if (Get-Command python3 -ErrorAction SilentlyContinue) { 'python3' } else { 'python' }
        function Get-ReferenceFile {
            param([string]$Name)
            Get-Content -Path (Join-Path $dataRoot "$Name.json") -Raw | ConvertFrom-Json
        }
        function Get-ReferenceEntry {
            param([string]$Name, [string]$Id)
            (Get-ReferenceFile $Name).entries | Where-Object id -EQ $Id
        }
    }

    It 'passes the schema, duplicate and older-layout checks' {
        $output = & $python (Join-Path $projectRoot 'scripts/Build-ReferenceData.py') --check 2>&1 | Out-String
        $LASTEXITCODE | Should -Be 0 -Because $output
    }

    It '<File> can be read by one loader' -ForEach $files {
        $data = Get-ReferenceFile $File
        $incomplete = $data.entries | Where-Object {
            -not ($_.id -and $_.displayName -and $_.classification -and $_.source -and $_.lastReviewed)
        }
        $incomplete | Should -BeNullOrEmpty
        $unused = $data.classifications.PSObject.Properties.Name |
            Where-Object { $_ -notin $data.entries.classification -and $_ -notin $data.entries.raiseWhen.classification }
        $unused | Should -BeNullOrEmpty -Because 'a class that nothing uses is a mistake in the file'
    }

    It '<File> is documented' -ForEach $files {
        Get-Content -Path (Join-Path $projectRoot 'docs/REFERENCE-DATA.md') -Raw | Should -Match ([regex]::Escape("data/$File.json"))
    }

    Context 'Role tiers' {
        It '<Name> has the ID that Microsoft publishes' -ForEach @(
            # Two of these were wrong until v3.8.0, so Teams and Fabric administrators were not recognized.
            @{ Name = 'Teams Administrator'; Id = '69091246-20e8-4a56-aa4d-066075b2a7a8'; Tier = 'tier-1' }
            @{ Name = 'Fabric Administrator'; Id = 'a9ea8996-122f-4c74-9520-8edcd192826c'; Tier = 'tier-1' }
            @{ Name = 'Exchange Administrator'; Id = '29232cdf-9323-42fd-ade2-1d097af3e4de'; Tier = 'tier-1' }
            @{ Name = 'Global Administrator'; Id = '62e90394-69f5-4237-9190-012177145e10'; Tier = 'tier-0' }
            @{ Name = 'Partner Tier2 Support'; Id = 'e00e864a-17c5-4a4b-9c06-f5b95a8d5bd8'; Tier = 'tier-0' }
            @{ Name = 'Global Reader'; Id = 'f2ef992c-3afb-46b9-b7cf-a126ee74c451'; Tier = 'tier-2' }
        ) {
            $entry = Get-ReferenceEntry 'role-tiers' $Id
            $entry.displayName | Should -Be $Name
            $entry.classification | Should -Be $Tier
        }

        It 'Tier 2 holds only roles that Microsoft labels as privileged' {
            $extra = (Get-ReferenceFile 'role-tiers').entries |
                Where-Object { $_.classification -eq 'tier-2' -and -not $_.microsoftPrivileged }
            $extra | Should -BeNullOrEmpty
        }
    }

    Context 'Mail flow rule actions' {
        It '<Id> to an outside address is hostile' -ForEach @(@{ Id = 'RedirectMessageTo' }, @{ Id = 'BlindCopyTo' }) {
            $rule = (Get-ReferenceEntry 'transport-rule-actions' $Id).raiseWhen | Where-Object test -EQ 'recipientOutsideTenant'
            $rule.classification | Should -Be 'hostile'
        }

        It 'no action is hostile without a condition' {
            (Get-ReferenceFile 'transport-rule-actions').entries.classification | Should -Not -Contain 'hostile'
        }

        It 'a condition never lowers the class' {
            $rank = @{ benign = 0; suspicious = 1; hostile = 2 }
            $lower = foreach ($entry in (Get-ReferenceFile 'transport-rule-actions').entries) {
                foreach ($rule in $entry.raiseWhen) {
                    if ($rank[$rule.classification] -lt $rank[$entry.classification]) { $entry.id }
                }
            }
            $lower | Should -BeNullOrEmpty
        }

        It 'the <Header> header pattern works in PowerShell' -ForEach @(
            @{ Header = 'X-MS-Exchange-Organization-SkipSafeAttachmentProcessing' }
            @{ Header = 'X-MS-Exchange-Organization-SkipSafeLinksProcessing' }
        ) {
            $rule = (Get-ReferenceEntry 'transport-rule-actions' 'SetHeaderName').raiseWhen | Where-Object test -EQ 'matches'
            $Header | Should -Match $rule.value
            'X-Company-Banner' | Should -Not -Match $rule.value
        }
    }

    Context 'Power Platform connectors' {
        It 'never recommends blocking a connector that Microsoft does not let you block' {
            $wrong = (Get-ReferenceFile 'power-platform-connectors').entries |
                Where-Object { -not $_.blockable -and $_.classification -eq 'blocked' }
            $wrong.id | Should -BeNullOrEmpty
        }

        It 'blocks the connectors that can call any address' {
            $open = (Get-ReferenceFile 'power-platform-connectors').entries | Where-Object category -EQ 'open-endpoint'
            $open.Count | Should -BeGreaterOrEqual 5
            $open.classification | Select-Object -Unique | Should -Be 'blocked'
        }
    }
}
