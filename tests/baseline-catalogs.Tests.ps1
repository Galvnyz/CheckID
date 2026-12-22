# Checks every rule catalog in data/baselines/ (#423) against its framework file and the
# roll-up checks in the registry. The JSON Schema step in validate.yml covers the rule shape.

BeforeDiscovery {
    $dataDir = Join-Path $PSScriptRoot '..' 'data'
    $script:catalogs = foreach ($file in Get-ChildItem -Path (Join-Path $dataDir 'baselines') -Filter '*.json') {
        @{ Key = $file.BaseName; CatalogPath = $file.FullName; FrameworkPath = Join-Path $dataDir 'frameworks' $file.Name }
    }
}

Describe 'Baseline catalog <Key>' -ForEach $catalogs {

    BeforeAll {
        $catalog = Get-Content -Path $CatalogPath -Raw | ConvertFrom-Json
        $framework = Get-Content -Path $FrameworkPath -Raw | ConvertFrom-Json
        $registry = Get-Content -Path (Join-Path $PSScriptRoot '..' 'data' 'registry.json') -Raw | ConvertFrom-Json
        $rules = @($catalog.rules)
        $usedProfiles = @($rules.profile | Sort-Object -Unique)
    }

    It 'Has a framework file that points back to it' {
        $catalog.frameworkId | Should -Be $Key
        $framework.registryKey | Should -Be $Key
        $framework.version | Should -Be $catalog.version
        $framework.baselineCatalog | Should -Be "data/baselines/$Key.json"
        $framework.totalControls | Should -Be $rules.Count
    }

    It 'Lists every recommendation once' {
        $rules.controlId | Group-Object | Where-Object Count -GT 1 | Should -BeNullOrEmpty
    }

    It 'Uses each Intune setting for one recommendation only' {
        # Two recommendations on one setting nearly always means that a pairing is wrong.
        $ids = $rules | Where-Object settingDefinitionId | ForEach-Object { $_.settingDefinitionId }
        $ids | Group-Object | Where-Object Count -GT 1 | ForEach-Object Name | Should -BeNullOrEmpty
    }

    It 'Has a framework profile and section for every rule' {
        $scored = @($framework.scoring.profiles.PSObject.Properties.Name)
        ($scored | Sort-Object) | Should -Be $usedProfiles
        $sections = @($framework.sections.PSObject.Properties.Name)
        foreach ($id in $rules.controlId) {
            # A section key is a number of one or more parts, such as 2 or 2.11.
            $sections | Where-Object { $id.StartsWith("$_.") } | Should -HaveCount 1 -Because "$id needs one section"
        }
    }

    It 'Has exactly one roll-up check per profile' {
        $rollups = @($registry.checks | Where-Object { $_.PSObject.Properties['baseline'] -and $_.baseline.frameworkId -eq $Key })
        ($rollups.baseline.profile | Sort-Object) | Should -Be $usedProfiles
    }
}
