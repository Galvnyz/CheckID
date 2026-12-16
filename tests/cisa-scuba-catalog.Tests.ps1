# The cisa-scuba framework file enumerates every ScubaGear policy under
# scoring.products.<Product>.policies, so consumers can report unmapped policies
# and catch mapped IDs that no longer exist (Galvnyz/M365-Assess#1092, #1094).

BeforeAll {
    $script:framework = Get-Content -Path (Join-Path $PSScriptRoot '..' 'data' 'frameworks' 'cisa-scuba.json') -Raw | ConvertFrom-Json
    $script:registry = Get-Content -Path (Join-Path $PSScriptRoot '..' 'data' 'registry.json') -Raw | ConvertFrom-Json
    $script:products = @($script:framework.scoring.products.PSObject.Properties)
    $script:policies = @($script:products | ForEach-Object { $_.Value.policies })
}

Describe 'CISA SCuBA catalog' {
    It 'policyCount matches each product''s policies list' {
        foreach ($product in $script:products) {
            @($product.Value.policies).Count | Should -Be $product.Value.policyCount -Because "$($product.Name) policyCount must match its policies list"
        }
    }

    It 'policies add up to totalControls with no duplicates' {
        $script:policies.Count | Should -Be $script:framework.totalControls
        @($script:policies | Sort-Object -Unique).Count | Should -Be $script:policies.Count
    }

    It 'every policy belongs to a product in the groups map' {
        $groupKeys = @($script:framework.groups.PSObject.Properties.Name)
        $orphans = @($script:policies | Where-Object { $groupKeys -notcontains (($_ -split '\.')[0..1] -join '.') })
        $orphans | Should -BeNullOrEmpty
    }

    It 'every SCuBA ID mapped in the registry exists in the catalog' {
        $mapped = foreach ($check in $script:registry.checks) {
            $block = $check.frameworks.'cisa-scuba'
            if ($block -and $block.controlId) { ([string]$block.controlId) -split '[;,]' | ForEach-Object { $_.Trim() } | Where-Object { $_ } }
        }
        $stale = @($mapped | Sort-Object -Unique | Where-Object { $script:policies -notcontains $_ })
        $stale | Should -BeNullOrEmpty -Because "mapped SCuBA IDs must exist in the catalog: $($stale -join ', ')"
    }
}
