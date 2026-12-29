#Requires -Modules @{ ModuleName = 'Pester'; ModuleVersion = '5.0.0' }

# The PowerShell code in docs/CONSUMER-GUIDE.md and docs/consumer-guide/ works against stand-in services.
# tests/test_consumer_guide.py does the same for the Python code, and checks the links.

BeforeDiscovery {
    $docs = Join-Path $PSScriptRoot '../docs'
    $pages = @(Get-Item (Join-Path $docs 'CONSUMER-GUIDE.md')) + @(Get-ChildItem (Join-Path $docs 'consumer-guide') -Filter '0*.md')
    $blocks = foreach ($page in $pages) {
        $number = 0
        foreach ($match in [regex]::Matches((Get-Content $page -Raw), '(?ms)^```powershell\r?\n(.*?)^```')) {
            $number++
            @{ Page = $page.Name; Number = $number; Code = $match.Groups[1].Value }
        }
    }
}

Describe 'Consumer guide PowerShell' {
    BeforeAll {
        # Load every block except the examples, which sign in to a real service.
        $docs = Join-Path $PSScriptRoot '../docs'
        $files = @(Join-Path $docs 'CONSUMER-GUIDE.md') + @((Get-ChildItem (Join-Path $docs 'consumer-guide') -Filter '0*.md').FullName)
        foreach ($file in $files) {
            foreach ($match in [regex]::Matches((Get-Content $file -Raw), '(?ms)^```powershell\r?\n(.*?)^```')) {
                if ($match.Groups[1].Value -notmatch '^# example') { . ([scriptblock]::Create($match.Groups[1].Value)) }
            }
        }

        function New-Reply {
            # What Invoke-WebRequest returns.
            param($Body, [int]$Status = 200, [hashtable]$Headers = @{})
            [pscustomobject]@{ StatusCode = $Status; Headers = $Headers; Content = ($Body | ConvertTo-Json -Depth 6) }
        }
        function New-Sender {
            # A $Send block that returns the given replies in order and records each address.
            param([object[]]$Reply)
            $script:sent = [System.Collections.Generic.List[string]]::new()
            $queue = [System.Collections.Generic.Queue[object]]::new($Reply)
            $log = $script:sent
            { param($Uri) $log.Add($Uri); $queue.Dequeue() }.GetNewClosure()
        }
        function New-Answer {
            # What a $Send block returns.
            param($Body, [int]$Status = 200, [hashtable]$Headers = @{})
            [pscustomobject]@{ StatusCode = $Status; Headers = $Headers; Body = ($Body | ConvertTo-Json -Depth 6 | ConvertFrom-Json) }
        }
        function Invoke-MgGraphRequest { param($Method, $Uri, $OutputType, [switch]$SkipHttpErrorCheck, $StatusCodeVariable, $ResponseHeadersVariable) }
    }

    BeforeEach {
        Mock Start-Sleep { }
        Mock Invoke-WebRequest { throw 'A test must not reach a real service.' }
    }

    It '<Page> block <Number> has no syntax errors' -ForEach $blocks {
        $errors = $null
        $null = [System.Management.Automation.Language.Parser]::ParseInput($Code, [ref]$null, [ref]$errors)
        $errors | Should -BeNullOrEmpty
    }

    It 'has PowerShell on every page' -ForEach @(@{ Pages = @($blocks.Page | Select-Object -Unique) }) {
        $Pages.Count | Should -Be 6
    }

    Context 'Pages' {
        It 'reads every page, including an empty one' {
            $send = New-Sender (New-Answer @{ value = @(@{ id = 1 }); next = 'https://a.example/2' }),
                (New-Answer @{ value = @(); next = 'https://a.example/3' }), (New-Answer @{ value = @(@{ id = 2 }) })
            $result = Read-AllPages -Send $send -Uri 'https://a.example/1' -NextLink next -Classify $graphClassify
            $result.Outcome | Should -Be 'ok'
            $result.Items.id | Should -Be 1, 2
            $sent | Should -Be 'https://a.example/1', 'https://a.example/2', 'https://a.example/3'
        }
        It 'returns no items when a page fails' {
            $send = New-Sender (New-Answer @{ value = @(@{ id = 1 }); next = 'https://a.example/2' }), (New-Answer @{ error = @{ code = 'x' } } 500)
            $result = Read-AllPages -Send $send -Uri 'https://a.example/1' -NextLink next -Classify $graphClassify
            $result.Outcome | Should -Be 'failed'
            $result.Items | Should -BeNullOrEmpty
        }
        It 'does not send the token to another host' {
            $send = New-Sender (New-Answer @{ value = @(@{ id = 1 }); next = 'https://b.example/2' })
            (Read-AllPages -Send $send -Uri 'https://a.example/1' -NextLink next -Classify $graphClassify).Outcome | Should -Be 'failed'
            $sent.Count | Should -Be 1
        }
        It 'reports a response without a list' {
            $send = New-Sender (New-Answer @{ id = 1 })
            (Read-AllPages -Send $send -Uri 'https://a.example/1' -NextLink next -Classify $graphClassify).Outcome | Should -Be 'failed'
        }
        It 'returns nothing for an object that was never set up' {
            $send = New-Sender ([pscustomobject]@{ StatusCode = 200; Headers = @{}; Body = $null })
            $result = Read-OneObject -Send $send -Uri 'https://a.example/1' -Classify $adminClassify
            $result.Outcome | Should -Be 'ok'
            $result.Items.Count | Should -Be 0
        }
    }

    Context 'Waiting' {
        It 'waits as long as the service asks' {
            $send = New-Sender (New-Answer @{} 429 @{ 'Retry-After' = [string[]]'17' }), (New-Answer @{ value = @() })
            (Read-AllPages -Send $send -Uri 'https://a.example/1' -NextLink next -Classify $graphClassify).Outcome | Should -Be 'ok'
            Should -Invoke Start-Sleep -Times 1 -Exactly -ParameterFilter { $Seconds -eq 17 }
        }
        It 'waits longer each time without a header, then gives up' {
            $send = New-Sender (1..5 | ForEach-Object { New-Answer @{} 429 })
            (Read-AllPages -Send $send -Uri 'https://a.example/1' -NextLink next -Classify $graphClassify).Outcome | Should -Be 'failed'
            Should -Invoke Start-Sleep -Times 4 -Exactly
            foreach ($wait in 2, 4, 8, 16) {
                Should -Invoke Start-Sleep -Times 1 -Exactly -ParameterFilter { $Seconds -ge $wait -and $Seconds -lt $wait + 2 }
            }
        }
    }

    Context 'Microsoft Graph' {
        It 'HTTP <Status> <Code> is <Outcome>' -ForEach @(
            @{ Status = 401; Code = 'InvalidAuthenticationToken'; Text = ''; Outcome = 'denied' }
            @{ Status = 403; Code = 'Authorization_RequestDenied'; Text = ''; Outcome = 'denied' }
            @{ Status = 403; Code = 'Authentication_RequestFromNonPremiumTenantOrB2CTenant'; Text = ''; Outcome = 'unlicensed' }
            @{ Status = 400; Code = 'BadRequest'; Text = 'Request not applicable to target tenant.'; Outcome = 'unlicensed' }
            @{ Status = 404; Code = 'Request_ResourceNotFound'; Text = ''; Outcome = 'absent' }
            @{ Status = 400; Code = 'BadRequest'; Text = ''; Outcome = 'failed' }
        ) {
            $result = & $graphClassify (New-Answer @{ error = @{ code = $Code; message = $Text } } $Status)
            $result.Outcome | Should -Be $Outcome
            $result.Reason | Should -Match "$Status $Code"
        }
        It 'reads through Invoke-MgGraphRequest' {
            Mock Invoke-MgGraphRequest {
                # The cmdlet sets these two variables for its caller.
                Set-Variable -Name $StatusCodeVariable -Value 200 -Scope Global
                Set-Variable -Name $ResponseHeadersVariable -Value @{} -Scope Global
                [pscustomobject]@{ value = @([pscustomobject]@{ id = 'p1' }) }
            }
            try { $result = Read-Graph '/v1.0/identity/conditionalAccess/policies' }
            finally { Remove-Variable -Name status, headers -Scope Global -ErrorAction SilentlyContinue }
            $result.Items.id | Should -Be 'p1'
            Should -Invoke Invoke-MgGraphRequest -Times 1 -Exactly -ParameterFilter {
                "$Uri" -eq 'https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies' -and $SkipHttpErrorCheck
            }
        }
    }

    Context 'Exchange Online and Security & Compliance' {
        It 'returns the results' {
            $result = Read-Exchange { 'a'; 'b' }
            $result.Outcome | Should -Be 'ok'
            $result.Items | Should -Be 'a', 'b'
        }
        It 'returns an empty list as an answer' {
            $result = Read-Exchange { }
            $result.Outcome | Should -Be 'ok'
            $result.Items.Count | Should -Be 0
        }
        It 'notices an error that did not stop the cmdlet' {
            (Read-Exchange { Write-Error 'Something broke' -ErrorAction Continue }).Outcome | Should -Be 'failed'
        }
        It '"<Text>" is <Outcome>' -ForEach @(
            @{ Text = "The operation couldn't be performed because object 'x' couldn't be found."; Outcome = 'absent' }
            @{ Text = 'Access is denied.'; Outcome = 'denied' }
            @{ Text = 'Response status code does not indicate success: 403 (Forbidden).'; Outcome = 'denied' }
            @{ Text = 'A parameter cannot be found.'; Outcome = 'failed' }
        ) {
            (Read-Exchange { throw $Text }.GetNewClosure()).Outcome | Should -Be $Outcome
        }
        It 'names a cmdlet that was not loaded' {
            $result = Read-Exchange { Get-SafeLinksPolicyThatIsNotHere -ErrorAction Stop }
            $result.Outcome | Should -Be 'denied'
            $result.Reason | Should -Match 'Get-SafeLinksPolicyThatIsNotHere'
        }
        It 'tries again when the server is busy' {
            $state = @{ Calls = 0 }
            $result = Read-Exchange { $state.Calls++; if ($state.Calls -lt 3) { throw 'The server is too busy.' }; 'done' }.GetNewClosure()
            $result.Items | Should -Be 'done'
            Should -Invoke Start-Sleep -Times 2 -Exactly
        }
        It 'counts a data loss prevention policy only when it and a rule are on' {
            $policies = 'on', 'no rule', 'rule off' | ForEach-Object { [pscustomobject]@{ Name = $_; Mode = 'Enable' } }
            $policies += [pscustomobject]@{ Name = 'test'; Mode = 'TestWithNotifications' }
            $rules = @(
                [pscustomobject]@{ ParentPolicyName = 'on'; Disabled = $false }
                [pscustomobject]@{ ParentPolicyName = 'test'; Disabled = $false }
                [pscustomobject]@{ ParentPolicyName = 'rule off'; Disabled = $true }
            )
            (Get-EnforcedDlpPolicy -Policies $policies -Rules $rules).Name | Should -Be 'on'
        }
    }

    Context 'Defender for Cloud Apps' {
        It 'pages, waits between pages and drops repeats' {
            $replies = [System.Collections.Generic.Queue[object]]::new()
            $replies.Enqueue((New-Reply @{ data = @(@{ _id = 'a' }, @{ _id = 'b' }); hasNext = $true }))
            $replies.Enqueue((New-Reply @{ data = @(@{ _id = 'b' }, @{ _id = 'c' }); hasNext = $false }))
            $skips = [System.Collections.Generic.List[int]]::new()
            Mock Invoke-WebRequest { $skips.Add(($Body | ConvertFrom-Json).skip); $replies.Dequeue() }
            $result = Read-CloudApps -ApiUrl 'https://t.eu.example.com/api/' -Authorization 'Bearer x' -Resource 'v1/alerts/'
            $result.Items._id | Should -Be 'a', 'b', 'c'
            $skips | Should -Be 0, 100
            Should -Invoke Invoke-WebRequest -Times 2 -Exactly -ParameterFilter { "$Uri" -eq 'https://t.eu.example.com/api/v1/alerts/' }
            Should -Invoke Start-Sleep -Times 1 -Exactly
        }
        It 'returns no records after an error' {
            Mock Invoke-WebRequest { New-Reply @{} 401 }
            (Read-CloudApps -ApiUrl 'https://t.eu.example.com/api' -Authorization 'Token x' -Resource 'subnet/').Outcome | Should -Be 'denied'
        }
    }

    Context 'Power Platform and Fabric' {
        It 'follows nextLink with the token' {
            $replies = [System.Collections.Generic.Queue[object]]::new()
            $replies.Enqueue((New-Reply @{ value = @(@{ name = 'one' }); nextLink = 'https://api.bap.microsoft.com/next' }))
            $replies.Enqueue((New-Reply @{ value = @(@{ name = 'two' }) }))
            Mock Invoke-WebRequest { $replies.Dequeue() }
            (Read-PowerPlatform -Token 'x' -What Environments).Items.name | Should -Be 'one', 'two'
            Should -Invoke Invoke-WebRequest -Times 2 -Exactly -ParameterFilter { $Headers.Authorization -eq 'Bearer x' -and $Method -eq 'GET' }
        }
        It 'reads tenant settings with POST, as one object' {
            Mock Invoke-WebRequest { New-Reply @{ disableTrialEnvironmentCreationByNonAdminUsers = $true } }
            (Read-PowerPlatform -Token 'x' -What TenantSettings).Items[0].disableTrialEnvironmentCreationByNonAdminUsers | Should -BeTrue
            Should -Invoke Invoke-WebRequest -Times 1 -Exactly -ParameterFilter { $Method -eq 'POST' }
        }
        It 'says that the app is not registered' {
            Mock Invoke-WebRequest { New-Reply @{} 403 }
            $result = Read-PowerPlatform -Token 'x' -What Policies
            $result.Outcome | Should -Be 'denied'
            $result.Reason | Should -Match 'not registered'
        }
        It 'follows the address of the next Fabric page' {
            $replies = [System.Collections.Generic.Queue[object]]::new()
            $replies.Enqueue((New-Reply @{ value = @(@{ settingName = 'A' }); continuationUri = 'https://api.fabric.microsoft.com/next' }))
            $replies.Enqueue((New-Reply @{ value = @(@{ settingName = 'B' }) }))
            Mock Invoke-WebRequest { $replies.Dequeue() }
            (Read-FabricTenantSetting -Token 'x').Items.settingName | Should -Be 'A', 'B'
        }
    }
}
