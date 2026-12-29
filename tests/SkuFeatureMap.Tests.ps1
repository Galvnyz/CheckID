Describe 'SKU Feature Map Integrity' {
    BeforeAll {
        $projectRoot = Split-Path -Parent $PSScriptRoot
        $mapPath = "$projectRoot/data/sku-feature-map.json"
        $registryPath = "$projectRoot/data/registry.json"

        $map = Get-Content -Path $mapPath -Raw | ConvertFrom-Json
        $registry = Get-Content -Path $registryPath -Raw | ConvertFrom-Json
        $registryCheckIds = [System.Collections.Generic.HashSet[string]]::new()
        foreach ($c in $registry.checks) { [void]$registryCheckIds.Add($c.checkId) }

        $featureGroups = $map.featureGroups
        $groupKeys = @($featureGroups.PSObject.Properties.Name)
        $skuTiers = $map.skuTiers
        $features = @($groupKeys | Where-Object { $featureGroups.$_.kind -eq 'feature' })

        # Service plan names from the list Microsoft publishes
        $published = Get-Content -Path "$PSScriptRoot/fixtures/sku-feature-map/service-plans.json" -Raw | ConvertFrom-Json
    }

    # --- Structure ---

    Context 'Top-level structure' {
        It 'Validates against its JSON Schema' {
            Get-Content -Path $mapPath -Raw |
                Test-Json -SchemaFile "$projectRoot/data/sku-feature-map.schema.json" -ErrorAction Stop |
                Should -BeTrue
        }

        It 'Has required top-level properties' {
            $props = $map.PSObject.Properties.Name
            $props | Should -Contain 'version' -Because 'version is required'
            $props | Should -Contain 'featureGroups' -Because 'featureGroups is required'
            $props | Should -Contain 'skuTiers' -Because 'skuTiers is required'
        }

        It 'Version follows semver format' {
            $map.version | Should -Match '^\d+\.\d+\.\d+$' `
                -Because 'version must follow MAJOR.MINOR.PATCH semver format'
        }

        It 'Has at least one feature group' {
            $groupKeys.Count | Should -BeGreaterOrEqual 1 `
                -Because 'there must be at least one feature group'
        }

        It 'Has E3 and E5 SKU tiers' {
            $tierNames = $skuTiers.PSObject.Properties.Name
            $tierNames | Should -Contain 'E3' -Because 'E3 tier is required'
            $tierNames | Should -Contain 'E5' -Because 'E5 tier is required'
        }
    }

    # --- Feature group fields ---

    Context 'Feature group field validation' {
        It 'Every feature group has all 8 required fields' {
            $requiredFields = @('displayName', 'description', 'category', 'servicePlans', 'detectionChecks', 'valueCategory', 'estimatedEffort', 'quickWin')
            foreach ($key in $groupKeys) {
                $group = $featureGroups.$key
                foreach ($field in $requiredFields) {
                    $group.PSObject.Properties.Name | Should -Contain $field `
                        -Because "feature group '$key' must have field '$field'"
                }
            }
        }

        It 'Every feature group category is a valid enum value' {
            $validCategories = @('Identity', 'Security', 'Compliance', 'Collaboration', 'Productivity')
            foreach ($key in $groupKeys) {
                $featureGroups.$key.category | Should -BeIn $validCategories `
                    -Because "'$key' category must be one of: $($validCategories -join ', ')"
            }
        }

        It 'Every feature group valueCategory is a valid enum value' {
            $validValueCategories = @('Security', 'Compliance', 'Productivity', 'Collaboration')
            foreach ($key in $groupKeys) {
                $featureGroups.$key.valueCategory | Should -BeIn $validValueCategories `
                    -Because "'$key' valueCategory must be one of: $($validValueCategories -join ', ')"
            }
        }

        It 'Every feature group estimatedEffort is a valid enum value' {
            $validEfforts = @('Low', 'Medium', 'High')
            foreach ($key in $groupKeys) {
                $featureGroups.$key.estimatedEffort | Should -BeIn $validEfforts `
                    -Because "'$key' estimatedEffort must be one of: $($validEfforts -join ', ')"
            }
        }

        It 'Every feature group quickWin is a boolean' {
            foreach ($key in $groupKeys) {
                $featureGroups.$key.quickWin | Should -BeOfType [bool] `
                    -Because "'$key' quickWin must be a boolean"
            }
        }

        It 'Every feature group has non-empty displayName and description strings' {
            foreach ($key in $groupKeys) {
                $featureGroups.$key.displayName | Should -Not -BeNullOrEmpty `
                    -Because "'$key' displayName must not be empty"
                $featureGroups.$key.description | Should -Not -BeNullOrEmpty `
                    -Because "'$key' description must not be empty"
            }
        }

        It 'Every feature group has a service plan, and detection checks or a note on what to look at' {
            foreach ($key in $groupKeys) {
                $group = $featureGroups.$key
                $group.servicePlans.Count | Should -BeGreaterOrEqual 1 `
                    -Because "'$key' must have at least one service plan"
                if (-not $group.detectionChecks.Count) {
                    $group.kind | Should -Be 'feature' -Because "'$key' is a setting, so checks measure it"
                    $group.presenceNote | Should -Not -BeNullOrEmpty -Because "no check covers '$key'"
                }
            }
        }
    }

    # --- Detection check references ---

    Context 'Detection check references' {
        It 'Every detectionChecks entry exists in registry.json' {
            $missing = @()
            foreach ($key in $groupKeys) {
                foreach ($checkId in $featureGroups.$key.detectionChecks) {
                    if (-not $registryCheckIds.Contains($checkId)) {
                        $missing += "$checkId (in '$key')"
                    }
                }
            }
            $missing | Should -BeNullOrEmpty `
                -Because "all detection check references must exist in registry.json"
        }
    }

    # --- Licensing ---

    Context 'Service plans' {
        BeforeDiscovery {
            # Copilot is an add-on. The published list predates the summer 2026 change that added
            # Remote Help to E3 and E5, and Endpoint Privilege Management to E5.
            $soldApart = 'remote-help', 'endpoint-privilege-management', 'microsoft-365-copilot'
            $e5Only = 'defender-identity', 'attack-simulation-training', 'safe-documents', 'privileged-access-management',
                'endpoint-dlp', 'insider-risk-management', 'communication-compliance', 'ediscovery-premium',
                'audit-premium', 'records-management', 'customer-key'
        }

        It 'Every servicePlans and includedPlans name is one that Microsoft publishes' {
            $used = @($groupKeys | ForEach-Object { $featureGroups.$_.servicePlans }) + $skuTiers.E3.includedPlans + $skuTiers.E5.includedPlans
            $used | Sort-Object -Unique | Where-Object { $_ -cnotin $published.servicePlans } | Should -BeNullOrEmpty `
                -Because 'a misspelled plan name never matches a tenant'
        }

        # Without: the features a product does not include. Everything else must match.
        It '<Product> includes the expected features' -ForEach @(
            @{ Product = 'Microsoft 365 E5'; Sku = 'SPE_E5'; Without = @($soldApart) }
            @{ Product = 'Microsoft 365 GCC G5'; Sku = 'M365_G5_GCC'; Without = @($soldApart) + 'windows-autopatch', 'privileged-access-management' }
            @{ Product = 'Microsoft 365 E5 GCC High'; Sku = 'SPE_E5_USGOV_GCCHIGH'; Without = @($soldApart) + 'windows-autopatch', 'privileged-access-management' }
            # The published list predates the summer 2026 change that added Defender for Office 365 Plan 1 to E3
            @{ Product = 'Microsoft 365 E3'; Sku = 'SPE_E3'; Without = @($soldApart) + $e5Only + 'privileged-identity-management', 'identity-protection', 'defender-safe-attachments', 'defender-safe-links', 'defender-antiphishing', 'defender-priority-accounts', 'defender-cloud-apps', 'defender-endpoint', 'customer-lockbox', 'power-bi-security' }
            @{ Product = 'Microsoft 365 A3'; Sku = 'M365EDU_A3_FACULTY'; Without = @($soldApart) + $e5Only + 'privileged-identity-management', 'identity-protection', 'defender-safe-attachments', 'defender-safe-links', 'defender-antiphishing', 'defender-priority-accounts', 'defender-cloud-apps', 'defender-endpoint', 'customer-lockbox', 'power-bi-security', 'windows-autopatch' }
            @{ Product = 'Microsoft 365 G3 GCC'; Sku = 'M365_G3_GOV'; Without = @($soldApart) + $e5Only + 'privileged-identity-management', 'identity-protection', 'defender-safe-attachments', 'defender-safe-links', 'defender-antiphishing', 'defender-priority-accounts', 'defender-cloud-apps', 'defender-endpoint', 'customer-lockbox', 'power-bi-security', 'windows-autopatch' }
            @{ Product = 'Microsoft 365 Business Premium'; Sku = 'SPB'; Without = @($soldApart) + $e5Only + 'privileged-identity-management', 'identity-protection', 'defender-priority-accounts', 'defender-cloud-apps', 'customer-lockbox', 'power-bi-security', 'windows-autopatch' }
            @{ Product = 'Microsoft 365 F3'; Sku = 'SPE_F1'; Without = @($soldApart) + $e5Only + 'privileged-identity-management', 'identity-protection', 'defender-safe-attachments', 'defender-safe-links', 'defender-antiphishing', 'defender-priority-accounts', 'defender-cloud-apps', 'defender-endpoint', 'dlp-policies', 'customer-lockbox', 'power-bi-security' }
        ) {
            $plans = $published.products.$Sku
            $plans | Should -Not -BeNullOrEmpty
            $missing = @($groupKeys | Where-Object { -not @($featureGroups.$_.servicePlans | Where-Object { $_ -cin $plans }) })
            $missing | Sort-Object | Should -Be ($Without | Sort-Object)
        }

        It 'The E3 tier includes Defender for Office 365 Plan 1' {
            $skuTiers.E3.includedPlans | Should -Contain 'ATP_ENTERPRISE' -Because 'Microsoft added it to E3 in summer 2026'
        }

        It 'Power BI is licensed by a Power BI plan' {
            $featureGroups.'power-bi-security'.servicePlans | Should -Match '^BI_AZURE_'
        }
    }

    # --- Features and settings ---

    Context 'Presence checks' {
        It 'Every presenceChecks entry exists in registry.json' {
            $features | ForEach-Object { $featureGroups.$_.presenceChecks } |
                Where-Object { -not $registryCheckIds.Contains($_) } | Should -BeNullOrEmpty
        }

        It 'Every presenceChecks entry is also a detection check of the same feature' {
            foreach ($key in $features) {
                $featureGroups.$key.presenceChecks | Where-Object { $_ -notin $featureGroups.$key.detectionChecks } |
                    Should -BeNullOrEmpty -Because "'$key' should list its presence checks in detectionChecks too"
            }
        }
    }

    Context 'Prerequisites' {
        It 'Every license that includes a feature also includes its prerequisites' {
            foreach ($key in $groupKeys) {
                foreach ($prerequisite in $featureGroups.$key.prerequisites) {
                    $groupKeys | Should -Contain $prerequisite
                    $featureGroups.$key.servicePlans | Where-Object { $_ -notin $featureGroups.$prerequisite.servicePlans } |
                        Should -BeNullOrEmpty -Because "'$key' must not wait for '$prerequisite' on a license without it"
                }
            }
        }
    }

    Context 'Effort' {
        It 'effortTier and quickWin agree with estimatedEffort' {
            $tiers = @{ Low = 'Quick Win'; Medium = 'Medium'; High = 'Strategic' }
            foreach ($key in $groupKeys) {
                $group = $featureGroups.$key
                $group.effortTier | Should -Be $tiers[$group.estimatedEffort] -Because "'$key' is $($group.estimatedEffort) effort"
                $group.quickWin | Should -Be ($group.estimatedEffort -eq 'Low') -Because "'$key' is $($group.estimatedEffort) effort"
            }
        }
    }

    # --- No duplicates ---

    Context 'Uniqueness constraints' {
        It 'Feature group keys are unique' {
            $dupes = $groupKeys | Group-Object | Where-Object { $_.Count -gt 1 }
            $dupes | Should -BeNullOrEmpty -Because 'feature group keys must be unique'
        }

        It 'No detection check appears in multiple feature groups' {
            $seen = @{}
            $duplicates = @()
            foreach ($key in $groupKeys) {
                foreach ($checkId in $featureGroups.$key.detectionChecks) {
                    if ($seen.ContainsKey($checkId)) {
                        $duplicates += "$checkId (in '$($seen[$checkId])' and '$key')"
                    }
                    $seen[$checkId] = $key
                }
            }
            $duplicates | Should -BeNullOrEmpty `
                -Because "each detection check should belong to exactly one feature group"
        }
    }

    # --- SKU tier plans ---

    Context 'SKU tier plan validation' -ForEach @('E3', 'E5') {
        It '<_> has at least one included plan' {
            $skuTiers.$_.includedPlans.Count | Should -BeGreaterOrEqual 1 `
                -Because "SKU tier '$_' must have at least one plan"
        }

        It '<_> has no duplicate plans' {
            $plans = $skuTiers.$_.includedPlans
            $dupes = $plans | Group-Object | Where-Object { $_.Count -gt 1 }
            $dupes | Should -BeNullOrEmpty `
                -Because "SKU tier '$_' must not have duplicate plans"
        }
    }
}
