# Checks every crosswalk written by scripts/Build-CisBenchmarkCrosswalk.py (#422):
# data/<framework-key>-crosswalk.json with a matching data/frameworks/<framework-key>.json.
# The Microsoft 365 v7 crosswalk has its own builder, but the same key naming, so it is
# skipped here and covered in registry-integrity.Tests.ps1.

BeforeDiscovery {
    $dataDir = Join-Path $PSScriptRoot '..' 'data'
    $script:benchmarks = foreach ($file in Get-ChildItem -Path $dataDir -Filter 'cis-*-crosswalk.json') {
        $key = $file.BaseName -replace '-crosswalk$', ''
        if ($key -like 'cis-m365*') { continue }
        @{ Key = $key; CrosswalkPath = $file.FullName; FrameworkPath = Join-Path $dataDir 'frameworks' "$key.json" }
    }
}

Describe 'CIS benchmark crosswalk <Key>' -ForEach $benchmarks {

    BeforeAll {
        $crosswalk = Get-Content -Path $CrosswalkPath -Raw | ConvertFrom-Json
        $framework = Get-Content -Path $FrameworkPath -Raw | ConvertFrom-Json
        $registry = Get-Content -Path (Join-Path $PSScriptRoot '..' 'data' 'registry.json') -Raw | ConvertFrom-Json
        $controls = @($crosswalk.controls.PSObject.Properties)
        $mapped = @($registry.checks | Where-Object { $_.frameworks.PSObject.Properties.Name -contains $Key })
    }

    It 'Has a framework file whose totalControls matches the crosswalk' {
        $framework.registryKey | Should -Be $Key
        $framework.totalControls | Should -Be $controls.Count
    }

    It 'Gives every recommendation a title, a section and a profile the framework scores' {
        $profileKeys = @($framework.scoring.profiles.PSObject.Properties.Name)
        $problems = foreach ($control in $controls) {
            if (-not $control.Value.title) { "$($control.Name): no title" }
            if ($control.Value.title -match '^\((L\d|BL|NG)\)') { "$($control.Name): title still has its profile prefix" }
            if (-not $control.Value.section) { "$($control.Name): no section" }
            if (-not $control.Value.profiles) { "$($control.Name): no profile" }
            foreach ($p in $control.Value.profiles) {
                if ($p -notin $profileKeys) { "$($control.Name): profile $p is not in the framework file" }
            }
            if ($control.Value.assessmentStatus -notin @('Manual', 'Automated')) { "$($control.Name): bad assessmentStatus" }
        }
        $problems | Should -BeNullOrEmpty
    }

    It 'Holds factual fields only, never CIS-authored prose' {
        $allowed = @('title', 'section', 'sectionNumber', 'profiles', 'assessmentStatus', 'safeguards', 'nist800_53', 'references')
        $extra = $controls | ForEach-Object { $_.Value.PSObject.Properties.Name } | Sort-Object -Unique | Where-Object { $_ -notin $allowed }
        $extra | Should -BeNullOrEmpty -Because 'see LICENSES/CIS-CONSUMER-SIDE.md'
    }

    It 'Resolves every registry mapping, with the profiles from the crosswalk' {
        $problems = foreach ($check in $mapped) {
            $entry = $check.frameworks.$Key
            $control = $crosswalk.controls.($entry.controlId)
            if (-not $control) { "$($check.checkId) -> $($entry.controlId) is not a recommendation"; continue }
            if (($entry.profiles -join ',') -ne ($control.profiles -join ',')) { "$($check.checkId): profiles differ from $($entry.controlId)" }
        }
        $problems | Should -BeNullOrEmpty
    }

    It 'Has at least one check for every recommendation' {
        $covered = @($mapped | ForEach-Object { $_.frameworks.$Key.controlId } | Sort-Object -Unique)
        $missing = @($controls.Name | Where-Object { $_ -notin $covered })
        $missing | Should -BeNullOrEmpty -Because 'a recommendation nothing can read still needs a manual check, so that it shows for review'
    }
}
