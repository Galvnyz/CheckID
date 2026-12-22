# Check ID namespaces

The first part of a check ID says which product the check belongs to. This page says which prefix to use for a new check, and which IDs were retired because two checks covered the same setting ([#386](https://github.com/Galvnyz/CheckID/issues/386), [#387](https://github.com/Galvnyz/CheckID/issues/387)).

## Rules

1. **An ID never changes meaning and is never reused.** Consumers store IDs in baselines, tickets and reports.
2. **One setting has one current check.** A second check for the same setting is deprecated, not deleted.
3. **The current check is the one that consumers already evaluate.** A new product name is not a reason to rename a check.
4. **A deprecated check stays in the registry until the next major version** (v4.0.0). It keeps its name, mappings and remediation, and gains `deprecatedFor` with the ID to use instead.
5. **The current check carries every CIS, CISA SCuBA, STIG and EIDSCA mapping of the checks it replaces.**

`tests/namespaces.Tests.ps1` enforces rules 2, 4 and 5.

## Which prefix to use

| Product area | Prefix for new checks | Older prefix | Decision |
|---|---|---|---|
| Conditional Access policies | `CA-` | `ENTRA-CA-` | Deprecated where a `CA-` check exists |
| Microsoft Entra ID (users, groups, apps, roles, authentication) | `ENTRA-` | `AZ-IDENTITY-` | Deprecated where an `ENTRA-` or `CA-` check exists |
| Defender for Office 365 and Exchange Online Protection policies | `DEFENDER-` | `EXO-ANTIPHISH`, `EXO-ANTISPAM`, `EXO-MALWARE` | Deprecated |
| Exchange Online (transport, mailboxes, organization) | `EXO-` | none | No change |
| Email DNS records | `DNS-` | `EXO-DKIM` | Deprecated |
| Power BI and Fabric tenant settings | `POWERBI-` | `PBI-` | Deprecated |
| Power Platform | `PP-` | none | No change |
| Microsoft Purview | `PURVIEW-` | `COMPLIANCE-` | Both stay. `COMPLIANCE-` is closed to new checks |
| Intune | `INTUNE-` | none | No change |
| SharePoint and OneDrive | `SPO-` | none | No change |
| Teams | `TEAMS-` | none | No change |
| Azure resources and subscriptions | `AZ-` | none | No change |
| Windows | `WIN-` | none | No change |

### Why `COMPLIANCE-*` checks keep their IDs

Microsoft now calls the product Purview, so new checks use `PURVIEW-`. The existing `COMPLIANCE-DLP-*`, `COMPLIANCE-LABELS-*`, `COMPLIANCE-COMMS-001`, `COMPLIANCE-ALERTPOLICY-001` and `COMPLIANCE-AUDIT-001` checks have no `PURVIEW-` twin that a consumer evaluates. A rename would break stored results and improve nothing. The one real duplicate was audit logging: `PURVIEW-AUDIT-001` is deprecated for `COMPLIANCE-AUDIT-001`.

### Why Entra settings move out of `AZ-IDENTITY-*`

The `AZ-IDENTITY-*` checks come from the CIS Azure benchmark, which includes Microsoft Entra settings. Those settings belong to the tenant, not to an Azure subscription, and every Microsoft 365 assessment needs them. Each one that has an `ENTRA-*` or `CA-*` check is deprecated for it.

These stay current:

| Check | Why |
|---|---|
| `AZ-IDENTITY-003` | Inventory of managed identities, which belong to Azure resources |
| `AZ-IDENTITY-022` | No `ENTRA-` or `CA-` check for multifactor authentication at device registration yet |
| `AZ-IDENTITY-023`, `-024`, `-025`, `-027`, `-042`, `-044` | Azure subscription roles and policies |
| `AZ-IDENTITY-028` | No `ENTRA-` check for passwordless methods in general yet |
| `AZ-IDENTITY-031` | No `ENTRA-` check for the per-user "remember multifactor authentication" setting yet |
| `AZ-IDENTITY-037`, `-038` | No `CA-` check for the Azure management API and the admin portals yet |
| `AZ-IDENTITY-045`, `-046` | No `ENTRA-` check for reviews of these role assignments yet |

When someone adds the missing `ENTRA-` or `CA-` check, set `deprecatedFor` on the `AZ-IDENTITY-` one in the same pull request.

## Deprecated checks

62 checks, deprecated in v3.8.0.

### Defender and Exchange

| Deprecated | Use instead | Setting |
|---|---|---|
| `EXO-ANTIPHISH-001` | `DEFENDER-ANTIPHISH-001` | Ensure that an anti-phishing policy has been created |
| `EXO-ANTISPAM-001` | `DEFENDER-ANTISPAM-001` | Ensure Exchange Online Spam Policies are set to notify administrators |
| `EXO-MALWARE-001` | `DEFENDER-ANTIMALWARE-001` | Ensure the Common Attachment Types Filter is enabled |

### Power BI

`PBI-TENANT-001` to `-003` each repeated part of another check.

| Deprecated | Use instead | Setting |
|---|---|---|
| `PBI-AUTH-001` | `POWERBI-AUTH-001` | Ensure 'Block ResourceKey Authentication' is 'Enabled' in Power BI |
| `PBI-API-001` | `POWERBI-AUTH-002` | Ensure access to APIs by Service Principals is restricted in Power BI |
| `PBI-PROFILE-001` | `POWERBI-AUTH-003` | Ensure Service Principals cannot create and use profiles in Power BI |
| `PBI-GUEST-001` | `POWERBI-GUEST-001` | Ensure guest user access is restricted in Power BI |
| `PBI-INVITE-001` | `POWERBI-GUEST-002` | Ensure external user invitations are restricted in Power BI |
| `PBI-CONTENT-001` | `POWERBI-GUEST-003` | Ensure guest access to content is restricted in Power BI |
| `PBI-LABELS-001` | `POWERBI-INFOPROT-001` | Ensure 'Allow users to apply sensitivity labels for content' is 'Enabled' in Power BI |
| `PBI-PUBLISH-001` | `POWERBI-SHARING-001` | Ensure 'Publish to web' is restricted in Power BI |
| `PBI-SCRIPT-001` | `POWERBI-SHARING-002` | Ensure 'Interact with and share R and Python' visuals is 'Disabled' in Power BI |
| `PBI-LINK-001` | `POWERBI-SHARING-003` | Ensure shareable links are restricted in Power BI |
| `PBI-SHARING-001` | `POWERBI-SHARING-004` | Ensure enabling of external data sharing is restricted in Power BI |
| `PBI-TENANT-001` | `POWERBI-SHARING-004` | Ensure enabling of external data sharing is restricted in Power BI |
| `PBI-TENANT-002` | `POWERBI-SHARING-001` | Ensure 'Publish to web' is restricted in Power BI |
| `PBI-TENANT-003` | `POWERBI-GUEST-001` | Ensure guest user access is restricted in Power BI |

### Purview

| Deprecated | Use instead | Setting |
|---|---|---|
| `PURVIEW-AUDIT-001` | `COMPLIANCE-AUDIT-001` | Ensure Microsoft 365 audit log search is Enabled |

### Same setting, two checks

M365-Assess found these when it compared the registry with what its collectors evaluate.

| Deprecated | Use instead | Setting |
|---|---|---|
| `DEFENDER-SECURESCORE-001` | `DEFENDER-SECUREMON-001` | Ensure continuous security monitoring via Microsoft Secure Score |
| `ENTRA-ADMIN-003` | `ENTRA-BREAKGLASS-001` | No break-glass emergency access account detected |
| `ENTRA-CA-001` | `CA-LEGACYAUTH-001` | Enable Conditional Access policies to block legacy authentication |
| `ENTRA-SESSIONAUTH-001` | `CA-LEGACYAUTH-001` | Enable Conditional Access policies to block legacy authentication |
| `ENTRA-CA-SESSIONFREQ-001` | `CA-SIGNIN-FREQ-001` | Ensure Sign-in frequency is enabled and browser sessions are not persistent for Administrative users |
| `ENTRA-GROUP-006` | `ENTRA-GROUP-003` | Ensure that only organizationally managed/approved public groups exist |
| `ENTRA-MFA-002` | `ENTRA-MFA-001` | Ensure all member users are 'MFA capable' |
| `ENTRA-ORGSETTING-002` | `FORMS-CONFIG-004` | Ensure Microsoft Forms phishing protection is enabled |
| `EXO-DKIM-001` | `DNS-DKIM-001` | Ensure that DKIM is enabled for all Exchange Online Domains |
| `EXO-TRANSPORT-002` | `EXO-FORWARD-001` | Ensure all forms of mail forwarding are blocked and/or disabled |
| `INTUNE-ENROLLMENT-001` | `INTUNE-ENROLL-001` | Ensure device enrollment for personally owned devices is blocked by default |
| `INTUNE-SECURITY-001` | `INTUNE-COMPLIANCE-001` | Ensure devices without a compliance policy are marked 'not compliant' |

### Microsoft Entra settings under `AZ-IDENTITY-*`

| Deprecated | Use instead | Setting |
|---|---|---|
| `AZ-IDENTITY-001` | `ENTRA-GUEST-003` | Guest User Count |
| `AZ-IDENTITY-002` | `ENTRA-ENTAPP-013` | Apps with expired credentials still present |
| `AZ-IDENTITY-004` | `ENTRA-TENANT-001` | Ensure 'Restrict non-admin users from creating tenants' is set to 'Yes' |
| `AZ-IDENTITY-005` | `ENTRA-SSPR-004` | Two authentication methods required to reset a password |
| `AZ-IDENTITY-006` | `ENTRA-PASSWORD-003` | Smart Lockout Threshold |
| `AZ-IDENTITY-007` | `ENTRA-PASSWORD-006` | Ensure smart lockout duration is at least 60 seconds |
| `AZ-IDENTITY-008` | `ENTRA-PASSWORD-002` | Ensure custom banned passwords lists are used |
| `AZ-IDENTITY-009` | `ENTRA-SSPR-005` | Users must register and periodically re-confirm SSPR methods |
| `AZ-IDENTITY-010` | `ENTRA-SSPR-006` | Users notified when their password is reset |
| `AZ-IDENTITY-011` | `ENTRA-SSPR-007` | All admins notified when another admin resets their password |
| `AZ-IDENTITY-012` | `ENTRA-CONSENT-001` | Ensure user consent to apps accessing company data on their behalf is not allowed |
| `AZ-IDENTITY-013` | `ENTRA-CONSENT-003` | User consent restricted to verified publishers only |
| `AZ-IDENTITY-014` | `ENTRA-APPREG-001` | Users Can Register Applications |
| `AZ-IDENTITY-015` | `ENTRA-GUEST-001` | Ensure that guest user access is restricted |
| `AZ-IDENTITY-016` | `ENTRA-GUEST-002` | Ensure guest user invitations are limited to the Guest Inviter role |
| `AZ-IDENTITY-017` | `ENTRA-ADMIN-002` | Ensure access to the Entra admin center is restricted |
| `AZ-IDENTITY-018` | `ENTRA-GROUP-007` | Ensure user access to groups features in My Groups is restricted |
| `AZ-IDENTITY-019` | `ENTRA-GROUP-001` | Ensure users cannot create security groups |
| `AZ-IDENTITY-020` | `ENTRA-GROUP-008` | Ensure owners cannot manage group membership requests in My Groups |
| `AZ-IDENTITY-021` | `ENTRA-GROUP-009` | Ensure users cannot create Microsoft 365 groups |
| `AZ-IDENTITY-026` | `ENTRA-ADMIN-001` | Ensure that between two and four global admins are designated |
| `AZ-IDENTITY-029` | `ENTRA-SECDEFAULT-001` | Security Defaults Enabled |
| `AZ-IDENTITY-030` | `CA-MFA-ALL-001` | Ensure multifactor authentication is enabled for all users |
| `AZ-IDENTITY-032` | `CA-NAMEDLOC-003` | Ensure trusted named locations are defined |
| `AZ-IDENTITY-033` | `CA-GEOBLOCK-001` | Ensure exclusionary geographic access controls are used |
| `AZ-IDENTITY-034` | `CA-DEVICECODE-001` | Ensure the device code sign-in flow is blocked |
| `AZ-IDENTITY-035` | `CA-MFA-ALL-001` | Ensure multifactor authentication is enabled for all users |
| `AZ-IDENTITY-036` | `CA-SIGNINRISK-001` | Enable Identity Protection sign-in risk policies |
| `AZ-IDENTITY-039` | `CA-TOKENPROT-001` | Ensure Token Protection is enforced for sign-in sessions |
| `AZ-IDENTITY-040` | `ENTRA-ADMINROLE-SEPARATION-001` | Ensure Admin Accounts are Separated from Daily-Use Accounts |
| `AZ-IDENTITY-041` | `ENTRA-PIM-002` | Ensure 'Access reviews' for Guest Users are configured |
| `AZ-IDENTITY-043` | `ENTRA-PIM-003` | Ensure 'Access reviews' for privileged roles are configured |

## For consumers

Skip a check that has `deprecatedFor`, and follow the field when you look up a stored result:

```powershell
$checks = Get-CheckRegistry -ExcludeDeprecated

$check = Get-CheckById 'PBI-PUBLISH-001'
if ($check.deprecatedFor) { $check = Get-CheckById $check.deprecatedFor }
```

```python
checks = {c["checkId"]: c for c in registry["checks"]}
current = [c for c in checks.values() if "deprecatedFor" not in c]

check = checks["PBI-PUBLISH-001"]
check = checks[check.get("deprecatedFor", check["checkId"])]
```

Severity and derived mappings can differ between a deprecated check and its replacement. Use the values of the replacement.

## Deprecate a check

1. Add `"deprecatedFor": "<current ID>"` after `collector` in `data/scf-check-mapping.json` or `data/az-assess-source-checks.json`.
2. Copy any CIS, SCuBA, STIG or EIDSCA mapping that only the old check has to the current one.
3. Rebuild the registry and add the pair to this page.
4. Run `Invoke-Pester tests/namespaces.Tests.ps1`.
