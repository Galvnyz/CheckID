# Changelog

All notable changes to the CheckID module will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [3.10.0] - 2026-12-31

### Added

- **Fifteen more features in the license map** ([Galvnyz/M365-Assess#1399](https://github.com/Galvnyz/M365-Assess/issues/1399)). `data/sku-feature-map.json` is now v2.3.0. A tenant that pays for Microsoft 365 E5 and ignores these saw no gap before.
  - Security: Defender for Identity, Attack Simulation Training, Safe Documents, Privileged Access Management, Windows Autopatch, Remote Help and Endpoint Privilege Management.
  - Compliance: Endpoint DLP, Insider Risk Management, Communication Compliance, eDiscovery (Premium), Audit (Premium), Records Management and Customer Key.
  - Productivity: Microsoft 365 Copilot.
  - `presenceNote` names the API and permission, the cmdlet, or the place in the portal that shows each one.
- **A contract version for the registry** ([#390](https://github.com/Galvnyz/CheckID/issues/390)). `contractVersion` in `registry.json` says whether a consumer can still read it. Major means that something was removed, minor that something was added, patch that a value or text changed. Releases 3.0.0 to 3.9.0 count as 1.0.0. This release is 1.1.0, because it adds fields.
  - CI compares each pull request with `main`, lists every change and fails when the version has not moved far enough ([#391](https://github.com/Galvnyz/CheckID/issues/391)). `scripts/check_contract_bump.py --write` sets it.
  - A consumer pins the major version in `.github/checkid-contract.yml` and calls `consumer-contract-gate.yml`, which stops a registry it was not written for ([#392](https://github.com/Galvnyz/CheckID/issues/392)).
  - A major bump sends an event to the consumers in `.github/cross-repo-consumers.yml` ([#393](https://github.com/Galvnyz/CheckID/issues/393)). `receive-contract-bump.yml` turns it into one migration issue there, with every change by check ([#394](https://github.com/Galvnyz/CheckID/issues/394)).
  - `docs/CROSS-REPO-CONTRACTS.md` has the rules ([#395](https://github.com/Galvnyz/CheckID/issues/395)), and `docs/consumer-guide/contract-gate.md` the setup for a consumer.
- **Every Critical and High check explains itself** ([#277](https://github.com/Galvnyz/CheckID/issues/277), [#279](https://github.com/Galvnyz/CheckID/issues/279)). 586 checks for Azure and Windows gained a `rationale`, an `impact` and two links that were tested. All 342 Microsoft 365 checks now have at least two links too ([#274](https://github.com/Galvnyz/CheckID/issues/274)).
- **`contentSource` says who wrote those texts** ([#270](https://github.com/Galvnyz/CheckID/issues/270)). A language model drafted them, and no person has reviewed them yet, so all are marked `llm-drafted`. `placeholder` marks a check without texts, and the build tags it `needs-authoring` ([#282](https://github.com/Galvnyz/CheckID/issues/282)).
- **`blastRadius` joins severity and disruption** ([#280](https://github.com/Galvnyz/CheckID/issues/280)), such as `high-impact, user-facing`.
- **CI guards the content.** A pull request fails when Critical and High checks lose explanations ([#281](https://github.com/Galvnyz/CheckID/issues/281)), gets a comment when it adds a broken link ([#275](https://github.com/Galvnyz/CheckID/issues/275)), and one issue gets a content report every week ([#294](https://github.com/Galvnyz/CheckID/issues/294)).
- `docs/authoring-guide.md` says how to write a rationale and an impact ([#269](https://github.com/Galvnyz/CheckID/issues/269)).
- A `LICENSE` file. The README and the module manifest already named the MIT license and linked to it.

### Changed

- **The docs match the registry again.** README, SCHEMA, VERSIONING, REFERENCES, the CheckID guide, the architecture page and the quality page were rewritten ([#400](https://github.com/Galvnyz/CheckID/issues/400) to [#403](https://github.com/Galvnyz/CheckID/issues/403), [#405](https://github.com/Galvnyz/CheckID/issues/405), [#406](https://github.com/Galvnyz/CheckID/issues/406)). `scripts/Build-DocFacts.py` fills in their numbers, tables and the example check, and CI fails when they are out of date or a link between pages is broken.
- `ConvertTo-LegacyRemediationString` now says that it goes away in v4.0.0. It said v3.3.0, which came out without that change.
- `rebuild-from-secframe.yml` sets the contract version and updates the docs.
- `detectionChecks` in the license map can be empty for a feature that no check covers yet. A setting still needs at least one.

### Fixed

- The ATT&CK version in `data/frameworks/mitre-attack.json` is v16, the one that SCF 2026.1 maps. It said v10.

## [3.9.0] - 2026-12-22

### Added

- **The license map says whether a feature is in use** ([#442](https://github.com/Galvnyz/CheckID/issues/442)). `data/sku-feature-map.json` (now v2.2.0) gains four fields. `docs/REFERENCE-DATA.md` explains how to read them.
  - `kind` separates a `feature` that a tenant can start using (15) from a `setting` of a service that is always on (13).
  - `presenceChecks` lists the checks that show a feature is turned on. `detectionChecks` stays the full list.
  - `licenseName` names the smallest license that includes a feature, such as Microsoft Entra ID P2.
  - `presenceNote` says what to look at for the two features that no check shows, Intune and Defender for Endpoint.
- Tests compare every plan name with Microsoft's published list, and check which features eight common products include.

### Fixed

- **Licensed features are found for every kind of plan** ([#442](https://github.com/Galvnyz/CheckID/issues/442)). The map only knew the plan names of commercial E3 and E5. It now covers small business, frontline, education and government plans too. Business Premium matches 22 of 28 features instead of 14, GCC G5 28 instead of 14, and F3 17 instead of 10.
- Power BI needs a Power BI plan, not an Exchange one. Priority account protection needs Defender for Office 365 Plan 2, not Plan 1.
- Conditional Access no longer waits for Intune and Identity Protection, which Entra ID P1 does not include.
- `effortTier` and `quickWin` now agree with `estimatedEffort` for every feature. Conditional Access is Medium effort and anti-malware is Low.
- `DEFENDER-SECURESCORE-001` moved from Defender for Endpoint to the tenant settings. Defender for Endpoint now lists `DEFENDER-VULNSCAN-001` and `DEFENDER-REALTIMESCAN-001`.
- The E3 tier includes Defender for Office 365 Plan 1, which Microsoft added in summer 2026.
- `data/sku-feature-map.schema.json` allows the fields that the map already had.

## [3.8.0] - 2026-12-22

### Added

- **`DNS-SPF-002` SPF enforcement** (Medium). `DNS-SPF-001` only checks that an SPF record exists; this check scores what the record does: Fail on `+all`, `?all`, no `all` mechanism, more than 10 DNS lookups, or two `v=spf1` records (the last two are RFC 7208 PermError); Warning on `~all` when the domain's DMARC is missing or at `p=none`; Pass on `-all`, or on `~all` behind DMARC `p=quarantine`/`p=reject` (matches CISA SCuBA MS.EXO.2.2v3, which accepts either fail qualifier). Mapped to SCF END-08 + NET-10 and SCuBA MS.EXO.2.2v3. A separate ID keeps CIS 2.1.8 (record published) unchanged on `DNS-SPF-001`.
- **`DNS-MTASTS-001` MTA-STS** (Low). Fails when a mail-receiving domain has no `_mta-sts` record, the HTTPS policy can't be fetched, or the policy is `mode: none`, or when an `enforce` policy's `mx:` lines miss a live MX host; Warning on `mode: testing`. Mapped to SCF NET-12 + CRY-03.

- **Consumer guide** ([#389](https://github.com/Galvnyz/CheckID/issues/389)). `docs/CONSUMER-GUIDE.md` explains how a tool reads a tenant: Microsoft Graph, Exchange Online PowerShell, Security & Compliance PowerShell, the Defender for Cloud Apps API, and the Power Platform and Fabric admin APIs.
  - Each page covers sign-in, limits, pages, what an error means and known traps, with code in PowerShell and Python that CI tests.
  - Every read has one of five outcomes, so a missing permission or plan is never scored as an empty tenant.
  - The 14 domain audits link to the pages they need. The Defender for Cloud Apps audit now says which of its API paths Microsoft does not document.

- **Reference data in one shape** ([#388](https://github.com/Galvnyz/CheckID/issues/388)). Lists that collectors look things up in now share `id`, `displayName`, `classification`, `source` and `lastReviewed`. `docs/REFERENCE-DATA.md` shows how to read them.
  - New `data/transport-rule-actions.json`: all 39 mail flow rule action parameters, classified as benign, suspicious or hostile, with the values that make one more serious.
  - New `data/power-platform-connectors.json`: a recommended data group for 128 Power Platform connectors, and whether Microsoft lets you block each one.
  - `data/role-tiers.json` grows from 20 to 48 roles. It adds every role that Microsoft labels as privileged, says why each role has its tier, and gains Tier 2 for read-only and narrow roles. Partner Tier2 Support, Hybrid Identity Administrator and Domain Name Administrator are Tier 0.
  - `data/microsoft-first-party-appids.json` was compared with Microsoft's list again. Nothing was missing.
  - Both older files keep their previous fields until v4.0.0. `scripts/Build-ReferenceData.py` writes those fields and checks all four files in CI.

- **Deprecated checks and namespace rules** ([#386](https://github.com/Galvnyz/CheckID/issues/386), [#387](https://github.com/Galvnyz/CheckID/issues/387)). 62 checks that repeat the setting of another check now carry `deprecatedFor` with the ID to use instead. They stay in the registry until v4.0.0, so nothing breaks. `docs/CHECKID-NAMESPACES.md` lists every pair and says which prefix a new check gets.
  - Power BI: `PBI-*` (14 checks) is deprecated for `POWERBI-*`. Email policies: `EXO-ANTIPHISH-001`, `EXO-ANTISPAM-001` and `EXO-MALWARE-001` for `DEFENDER-*`.
  - Microsoft Entra settings: 32 `AZ-IDENTITY-*` checks for the `ENTRA-*` or `CA-*` check of the same setting.
  - Purview: new checks use `PURVIEW-*`. Existing `COMPLIANCE-*` checks keep their IDs.
  - 13 single duplicates, such as `ENTRA-CA-001` for `CA-LEGACYAUTH-001`.
  - `Get-CheckRegistry` gains `-ExcludeDeprecated`. New `tests/namespaces.Tests.ps1` checks the targets and their benchmark mappings.

- **Microsoft Learn links and path age on portal remediation** ([#362](https://github.com/Galvnyz/CheckID/issues/362)). `remediation.portal` gains `learnUrl`, `learnTitle`, `pathAsOfVersion` and `pathStaleness` (`verified`, `may-rot` or `deprecated`). Consumers should show the Learn link first and the click path as a quick reference; `docs/SCHEMA-MIGRATION-3.x.md` shows how. All Microsoft 365 checks and the Entra `AZ-IDENTITY-*` checks have the fields. `SPO-SWAY-001` has no Learn link, because Microsoft documents Sway elsewhere.
  - New `tests/portal-paths.Tests.ps1` enforces ADR 0002: one name per portal, and only current top-level menus for the Microsoft Entra admin center.
  - `ENTRA-APPMGMT-001` to `-004` gain a `graph` remediation, and `SPO-B2B-001`, `SPO-LOOP-001` and `SPO-LOOP-002` a `powershell` one.

- **CIS baselines for Microsoft Edge and Office** ([#424](https://github.com/Galvnyz/CheckID/issues/424)). Two more rule catalogs: 147 rules for CIS Microsoft Edge v5.0.1 (`cis-edge-v5`) and 240 for CIS Microsoft Office Enterprise v2.0.0 (`cis-office-enterprise-v2`). CIS writes both benchmarks for Group Policy, so each rule names the Intune setting that writes the same registry value. Four Office rules about macro publisher signatures are manual, because Intune has no setting for them.
  - Four roll-up checks, `INTUNE-BASELINE-006` to `-009`, score one benchmark profile each.
  - Catalogs gain `userScope` (a user-scoped policy counts too), and rules gain `childTest` (one switch per application) and the `jsonProperty` test. `docs/BASELINE-CATALOGS.md` explains all three.
  - New `scripts/Test-BaselineSettingId.ps1` compares every setting ID and option in the catalogs with the definitions in Microsoft Graph.
  - Six Windows 11 and Defender rules carried the name of the section above them in the spreadsheet instead of their own; `section` now follows the recommendation number.

- **CIS Intune baselines for Windows 11 and Defender Antivirus** ([#423](https://github.com/Galvnyz/CheckID/issues/423)). New `data/baselines/` holds one rule per recommendation: 419 for CIS Microsoft Intune for Windows 11 v5.0.1 (`cis-intune-win11-v5`) and 55 for CIS Microsoft Intune for Microsoft Defender Antivirus v1.0.1 (`cis-intune-defender-av-v1`). Each rule names the Intune `settingDefinitionId` and the values that pass, so a consumer can score a tenant's policies. 431 rules read a Settings Catalog setting, 7 read a compliance policy, and 36 (Windows services) are manual.
  - Five roll-up checks, `INTUNE-BASELINE-001` to `-005`, score one benchmark profile each. Their new optional `baseline` field names the catalog and profile.
  - The two framework files carry a new `baselineCatalog` field and have no registry mappings. A consumer that scores frameworks from registry mappings should skip them.
  - New `scripts/Build-CisIntuneCatalog.py` builds a catalog from a licensed spreadsheet and build kit, neither of which is committed. `docs/BASELINE-CATALOGS.md` explains how to evaluate a rule.

- **CIS Power Platform benchmark (`cis-power-platform-v1`)** ([#422](https://github.com/Galvnyz/CheckID/issues/422)). All 16 recommendations of the CIS Microsoft Dynamics 365 Power Platform Benchmark v1.0.1 now have at least one check.
  - The nine `PP-*` checks that M365-Assess carried as local extensions move upstream with their IDs, names, severities and SCuBA mappings unchanged: environment creation, data policies, tenant isolation, content security policy, Power Pages and sharing.
  - Ten new manual checks cover what the public admin API does not expose: environment access (`PP-ENVACCESS-001`), session timeouts (`PP-SESSION-001`), role scope, export privileges and administrator review (`PP-ROLES-001` to `-003`), attachments (`PP-ATTACHMENT-001`), customer-managed keys (`PP-CMK-001`), queue email (`PP-EMAIL-001`), auditing (`PP-AUDIT-001`) and new app alerts (`PP-ALERT-001`).
  - Four Entra and Conditional Access checks gain a Power Platform mapping where the benchmark asks for the same setting: `ENTRA-CLOUDADMIN-001`, `ENTRA-CLOUDADMIN-002`, `CA-MFA-ALL-001` and `CA-GEOBLOCK-001`.
  - New `scripts/Build-CisBenchmarkCrosswalk.py` builds a crosswalk of factual fields from any CIS benchmark spreadsheet, and the new source field `cisBenchmarkControlIds` maps a check to a recommendation in it. New collector value `PowerPlatform`.

- **CIS prose importer reads any CIS benchmark spreadsheet** ([#421](https://github.com/Galvnyz/CheckID/issues/421)). `tools/import-cis-prose.py` works out the framework key from the file name and writes `data/<framework-key>-authored.local.json` per benchmark (M365 v6 and v7, Power Platform, Intune for Windows 11 and Defender Antivirus, Edge, Office, Windows Server 2025, and any other CIS export). New `--benchmark`, `--file` and `--list` options; with no options it now imports every benchmark in `--cis-dir` instead of only M365 v6. `Build-Registry.py` merges each artifact into the matching framework's `cisAuthored` block. CI runs the whole Python test suite.

- `scripts/Validate-NoCisProse.py`, run in CI: fails when a check description, impact rationale or remediation note carries phrases typical of copied CIS prose, or when an `AzAssess` description runs past 300 characters.

### Fixed

- **Two wrong role IDs in `role-tiers.json`.** The entry for Teams Administrator had the ID of Search Editor, and the ID for Fabric Administrator is not in Microsoft's list. Checks that read the file did not see those administrators.
- **Two wrong CIS mappings.** `ENTRA-BREAKGLASS-001` pointed at CIS 1.1.4 (reduced licenses for administrators) and now points at 1.1.2 (emergency access accounts). `EXO-ANTIPHISH-001` pointed at 4.2 (device enrollment) and now points at 2.1.7. `COMPLIANCE-AUDIT-001` gains the HIPAA, PCI DSS, CIS Controls and Essential Eight mappings for audit logging that only `PURVIEW-AUDIT-001` had.
- **322 portal paths corrected** ([#362](https://github.com/Galvnyz/CheckID/issues/362), [#399](https://github.com/Galvnyz/CheckID/issues/399)). Paths no longer go through menus that Microsoft removed, such as `Protection` and `Security` in the Microsoft Entra admin center, and each portal has one name. `docs/audits/portal-paths-2026-12.md` lists every change. The four `SPO-*` checks whose setting is not in the admin center (`SPO-B2B-001`, `SPO-MALWARE-002`, `SPO-SCRIPT-001`, `SPO-LOOP-002`) lose their `portal` block and keep a PowerShell command. The path for CIS 5.2.4.1 (self-service password reset for all users) is on `ENTRA-SSPR-003`, a manual check; `ENTRA-SSPR-001` is the registration campaign.
- **Broken reference links.** 42 Microsoft Learn pages cited by checks no longer exist and two redirected to an unrelated page; each citation now points to the current page. Another 40 follow their redirect.
- **Remediation notes with a gap.** 47 notes ended mid-sentence or had a stray `. .` where a menu path had been cut out.
- **`ENTRA-CLOUDADMIN-001` and `ENTRA-SSPR-002` are now marked automated.** Both carried `hasAutomatedCheck: false`, but M365-Assess evaluates them from Graph (cloud-only Global Admins from `onPremisesSyncEnabled`; admin SSPR from `authorizationPolicy.allowedToUseSSPR`). `registry.json` was edited in place, so the derived effort `complexity` for these two drops by one on the next full `Build-Registry.py` run.
- **`ENTRA-ORGSETTING-004` (CIS 1.3.9 shared Bookings) moved to the `ExchangeOnline` collector.** Its only read path is Exchange (`Get-OrganizationConfig` `BookingsEnabled` and `Get-OwaMailboxPolicy` `BookingsMailboxCreationEnabled`), so M365-Assess emits it from the Exchange collector.
- **CIS Benchmark prose removed from `WIN-*` and `AZ-*` descriptions** ([#420](https://github.com/Galvnyz/CheckID/issues/420)). 758 checks (all 454 `WIN-*` from the Windows Server 2025 benchmark and 304 of 360 `AZ-*` from the Azure benchmarks) carried benchmark Description text in `scf.controlDescription`, against `LICENSES/CIS-CONSUMER-SIDE.md`. Each is now a short CheckID-authored sentence written from the recommendation title by the new `scripts/cis_derived_description.py`, in `data/az-assess-source-checks.json`, `data/registry.json` and `candidates/az-candidates.json`. `Build-CisAzureCandidates.py` no longer copies the benchmark description into new candidates. Consumers that showed the long description will now show one sentence; licensed users can layer the original text back locally once the importer handles more benchmarks ([#421](https://github.com/Galvnyz/CheckID/issues/421)).
- **The CIS Microsoft 365 v6.0.1 benchmark has 140 recommendations, not 139.** `totalControls` in `cis-m365-v6.json` was one short. It went unnoticed until the corrected `ENTRA-BREAKGLASS-001` mapping covered the last one.

## [3.7.0] - 2026-12-17

### Changed

- **ISO/IEC 27001 view labelled as Annex A reference controls** ([Galvnyz/CheckID#356](https://github.com/Galvnyz/CheckID/issues/356), [Galvnyz/M365-Assess#871](https://github.com/Galvnyz/M365-Assess/issues/871)). `iso-27001.json` keeps the same control IDs as `iso-27002.json` (Annex A mirrors 27002's controls), and its label and description now say it is an Annex A reference view, not a certification verdict. `/local/` is git-ignored for licensed source documents.
- **STIG mappings rebased on the DISA Microsoft Entra ID STIG V1R2** ([Galvnyz/M365-Assess#1098](https://github.com/Galvnyz/M365-Assess/issues/1098)). The previous `V-2603xx` IDs are not in the current DISA library. Ten checks now map to six of the ten Entra ID STIG rules: MFA `V-270233` (CAT I), lockout `V-270208`, consent banner via Terms of Use `V-270209`, privilege request notification `V-270255`, PIM `V-270335` and banned passwords `V-270475`. Checks mapped only to the retired IDs lose their `stig` entry. Not mapped: session lock (`V-270200`), 35-day inactive accounts (`V-270204`), audit off-loading (`V-270227`), and the 180-day password lifetime (`V-270239`), which conflicts with the CIS never-expire recommendation that `ENTRA-PASSWORD-001` checks. The registry's `stig` mapping count drops from 13 to 10 as a result; downstream mapping-count checks should expect it.
- **`stig` framework groups by CAT.** New `groupBy: control-lookup` strategy with a `controlGroups` map (controlId to group key), for frameworks whose IDs are opaque. `stig.json` declares CAT I/II/III, scopes `totalControls` to the 10 Entra ID rules, and its description notes that DISA publishes no STIG for Exchange Online, SharePoint Online or Teams, while the Office 365 ProPlus STIG covers desktop apps configured on endpoints. STIG rule titles added to `framework-titles.json`.

## [3.6.0] - 2026-12-16

### Added

- **CIS M365 v7 gap checks** (from [Galvnyz/M365-Assess#1148](https://github.com/Galvnyz/M365-Assess/issues/1148) to [#1152](https://github.com/Galvnyz/M365-Assess/issues/1152)). Twenty new checks, each pinned to its v7 recommendation with `cisM365V7ControlId`: app management policy `ENTRA-APPMGMT-001` to `-004` (5.1.5.3 to 5.1.5.6); SSPR manual checks `ENTRA-SSPR-004` to `-007` (5.2.4.2 to 5.2.4.5); Conditional Access `CA-SIGNIN-FREQ-002`, `CA-NAMEDLOC-003`, `CA-GEOBLOCK-001`, `CA-TOKENPROT-001`, `CA-AUTHTRANSFER-001` (5.2.2.13 to 5.2.2.17); groups `ENTRA-GROUP-007` to `-009` (5.1.3.2 to 5.1.3.4); `ENTRA-PASSWORD-006` lockout duration (5.2.3.9); `ENTRA-AUTHMETHOD-009` Authenticator on companion apps (5.2.3.10); `EXO-OWA-002` personal accounts and calendars (6.3.2); `DEFENDER-AIR-001` AIR remediation (2.4.5, manual).

- **CIS Microsoft 365 Foundations v7.0.0 framework (`cis-m365-v7`)** (from [Galvnyz/M365-Assess#1096](https://github.com/Galvnyz/M365-Assess/issues/1096)). New `data/frameworks/cis-m365-v7.json` (160 recommendations, same E3/E5 L1/L2 profile scoring as v6) and `data/cis-m365-v7-crosswalk.json`, built by the new `scripts/Build-CisM365V7Crosswalk.py` from the licensed v7 spreadsheet. The crosswalk holds factual fields only (number, title, section, profiles, assessment status, safeguards, default value, reference URLs) plus the v6 -> v7 recommendation map: 138 v6.0.1 recommendations carry into v7 (all but one keep their number; 5.1.3.2 became 5.1.3.1), 2 were removed (5.1.3.1 guest dynamic group, 7.3.2 OneDrive sync on unmanaged devices), and 22 are new. `Build-Registry.py` now adds a `cis-m365-v7` mapping to every check whose v6 recommendation survived, and to checks that pin `cisM365V7ControlId` in `data/scf-check-mapping.json` (`ENTRA-APPREG-001` -> 5.1.2.2, `ENTRA-PASSWORD-003` -> 5.2.3.8). 167 checks now map to 139 of the 160 v7 recommendations.

### Changed

- `cis-m365-v6` is marked superseded in its catalog description and moves to the end of the display order; it stays available for engagements still benchmarked against v6.0.1.

### Fixed

- **HIPAA criteria keys are bare CFR numbers** (`164.308`, not `§164.308`) in `data/frameworks/hipaa.json`, so they match the registry `controlId` values. The section-sign keys made criteria-coverage grouping match nothing in M365-Assess.

## [3.5.0] - 2026-12-16

**Theme:** Framework catalogs as the source of truth. CISA SCuBA moves to the ScubaGear v2.0.0 baselines with a re-audited mapping, framework files carry their own grouping taxonomy so downstream syncs stop regressing it, and the Microsoft first-party AppId list becomes canonical reference data. Minor release: new optional framework fields and a new data file; no exported-function or registry-field change.

### Added

- **Framework grouping taxonomy owned upstream** ([#411](https://github.com/Galvnyz/CheckID/pull/411), closes the stopgap in [Galvnyz/M365-Assess#914](https://github.com/Galvnyz/M365-Assess/issues/914)). `data/frameworks/*.json` now carry `groupBy`, `groupLabel`, `groups`/`sections`, `taxonomyDecision` and `taxonomyReason`, which M365-Assess had added by hand and every sync overwrote. Native grouping axes added for ISO/IEC 27017, NIST 800-171, and the remaining frameworks without one; PCI-DSS appendices completed; 31 previously orphaned CIS M365 v6 checks relabelled under sections 4 (Intune) and 9 (Fabric / Power BI).
- **`data/microsoft-first-party-appids.json`** ([#412](https://github.com/Galvnyz/CheckID/pull/412), closes [#361](https://github.com/Galvnyz/CheckID/issues/361)): 280 Microsoft first-party AppIds and 4 owner tenants, with a JSON schema and Pester coverage, so consumers stop keeping drifting copies.

### Changed

- **CISA SCuBA catalog moved to the ScubaGear v2.0 baselines** (from [Galvnyz/M365-Assess#1092](https://github.com/Galvnyz/M365-Assess/issues/1092)). ScubaGear v2.0.0 replaced the Defender baseline with Security Suite (`MS.SECURITYSUITE.*`), dropped the Intune baseline, and renumbered or retired several AAD and EXO policies. `data/frameworks/cisa-scuba.json` now lists the seven v2.0.0 products (AAD, EXO, Security Suite, SharePoint, Teams, Power BI, Power Platform) with `totalControls` 112, down from 134. The catalog follows ScubaGear's main branch after the v2.0.0 tag, which has 109 policies; main adds `MS.AAD.2.4v1` and `MS.SECURITYSUITE.9.1v1`/`9.2v1` and moves `MS.AAD.2.3` to `v2`, and four of the mapped IDs are among those. `scoring.products.<Product>` now carries `policyCount` and the full `policies` list, so consumers can report unmapped policies and stale IDs; `tests/cisa-scuba-catalog.Tests.ps1` checks the list against `totalControls` and the registry.
- **`cisaScubaControlId` re-audited against the v2.0.0 policy text.** 52 checks mapped to 47 SCuBA IDs before; 84 checks now map to 76 of the 112 v2.0.0 policies, and every mapped ID exists in v2.0.0. Changes by product:
  - **SharePoint, Teams, Power BI** (0 → 27 policies, refs [Galvnyz/M365-Assess#955](https://github.com/Galvnyz/M365-Assess/issues/955)): existing `SPO-*`, `TEAMS-*` and `POWERBI-*` checks mapped. Power BI maps 8 of 8.
  - **Security Suite**: `MS.DEFENDER.*` re-homed and extended to the connection filter, anti-spam, outbound spam, alert policy, audit and DLP checks (15 policies).
  - **Fixed mis-mappings**: the DNS checks were rotated (SPF → DKIM ID, DKIM → DMARC ID, DMARC → SPF ID); the guest invite pair (`ENTRA-GUEST-002`/`-004`) was swapped; the consent and app-registration checks were shifted by one policy; the device-compliance and phishing-resistant CA checks pointed at the neighbouring AAD 3.x policy; `ENTRA-CLOUDADMIN-001` pointed at 7.4 (permanent assignments) instead of 7.3 (cloud-only accounts).
  - **Removed** where no v2.0.0 policy matches: the three `MS.INTUNE.*` mappings, access-review checks (`ENTRA-PIM-002`/`-003`), `ENTRA-BREAKGLASS-001`, `CA-EXCLUSION-001`, `CA-SIGNIN-FREQ-001`, `CA-INTUNE-001`, `CA-MFA-ADMIN-001`, `ENTRA-STALEADMIN-001`, `ENTRA-ROLEGROUP-001`, `ENTRA-APPS-002`, `ENTRA-PIM-005`.
  - **Full registry rebuild** with `Build-Registry.py` against SCF `scf.db` 2026.1. Apart from `schemaVersion`/`dataVersion`, the only change from the in-place edit is the NIST 800-53 enrichment that is derived from SCuBA IDs via `scuba-nist-mapping.json`: 69 checks' `nist-800-53` mappings follow their new SCuBA policies (62 control IDs added, 37 removed). Every other field rebuilds byte-identical, which confirms the in-place `cisa-scuba` edit.

## [3.4.1] - 2026-06-13

**Theme:** Maintenance & data hygiene. Corrects a false-automation claim (`ENTRA-SSPR-002`), restores CIS M365 v6 §5.2.4.1 coverage as `ENTRA-SSPR-003`, de-jargons the `StrykerReadiness` collector to `CriticalExposure` (M365-Assess [#968](https://github.com/Galvnyz/M365-Assess/issues/968)), materializes the deferred [#347](https://github.com/Galvnyz/CheckID/issues/347) CIS M365 v6 phase-1 enrichment fields, and adopts the initial ADR set ([#399](https://github.com/Galvnyz/CheckID/issues/399)). Patch release — data corrections only; no schema, registry-field, or module-API shape change (the collector value rename is downstream-coordinated and non-breaking).

### Fixed

- **`ENTRA-SSPR-002` false-automation claim corrected.** The "SSPR enabled for admin accounts" check has been claiming `hasAutomatedCheck: true` despite no supported Microsoft Graph endpoint existing for the SSPR enablement scope (only the undocumented `main.iam.ad.ext.azure.com` internal API). Confirmed by inspecting Galvnyz/M365-Assess: no collector references this CheckID; the related ENTRA-SSPR-001 collector at `Entra/EntraPasswordAuthChecks.ps1` self-acknowledges the gap (`CurrentValue: 'Not auto-measurable via Microsoft Graph'`). Flipped to `hasAutomatedCheck: false` with portal-only remediation and a `notes` block documenting the no-supported-endpoint state. Per [ADR-0005](docs/adr/0005-coverage-gaps-without-graph-api.md). Stale parent path also corrected from `Protection >` to `Entra ID >` per [ADR-0002](docs/adr/0002-portal-path-vocabulary.md).
- **CIS M365 v6 §5.2.4.1 coverage restored as `ENTRA-SSPR-003`.** PR [#397](https://github.com/Galvnyz/CheckID/pull/397) removed the §5.2.4.1 (All-users SSPR enablement) mapping from `ENTRA-SSPR-001` during the MFA Registration Campaign rebadge with the comment "a future ENTRA-SSPR-002 will measure actual SSPR enablement" — but the existing ENTRA-SSPR-002 measures admin-only SSPR, a different control. Filed `ENTRA-SSPR-003` as the All-users SSPR enablement entry, `hasAutomatedCheck: false` (same no-supported-endpoint situation as SSPR-002), with the CIS 5.2.4.1 mapping restored. Per [ADR-0005](docs/adr/0005-coverage-gaps-without-graph-api.md): file uncoverable controls as manual entries with full framework mappings rather than skip them or claim false automation.

### Changed

- **Collector `StrykerReadiness` renamed to `CriticalExposure`** (surfaced by [Galvnyz/M365-Assess#968](https://github.com/Galvnyz/M365-Assess/issues/968)). The `StrykerReadiness` codename read as insider jargon to report viewers; `CriticalExposure` ties the collector to the report's "Critical exposure" section (renamed in M365-Assess #962). Affects the 9 checks that carry it: `ENTRA-ROLEGROUP-001`, `ENTRA-STALEADMIN-001`, `ENTRA-BREAKGLASS-001`, `ENTRA-SYNCADMIN-001`, `ENTRA-APPS-002`, `CA-EXCLUSION-001`, `INTUNE-RBAC-001`, `INTUNE-MAA-001`, `INTUNE-WIPEAUDIT-001`. Renamed across the source mapping (`data/scf-check-mapping.json`), the generated `data/registry.json` (targeted value edit — `collector` is a verbatim pass-through, so the result is identical to a rebuild for this field; a full `Build-Registry.py` rerun was not run since it requires the upstream `scf.db`), the `collector` enum in `data/registry.schema.json`, the `$knownCollectors` allow-list in `tests/registry-integrity.Tests.ps1`, the `_COLLECTOR_TAGS` key in `scripts/Build-Registry.py` (tags `["identity", "privileged-access"]` preserved), and the `data/scf-migration-review.csv` review artifact. **Non-breaking — already coordinated downstream:** M365-Assess [PR #982](https://github.com/Galvnyz/M365-Assess/pull/982) (merged) made its sync allow-list (`controls/sync-scope.json`), `Show-CheckProgress` maps, and report `criticalExposure` flag accept **both** `StrykerReadiness` and `CriticalExposure`, so the next `sync-checkid` run after a CheckID release flips the value with no flag-day. M365-Assess drops the legacy name and refreshes its `COMPLIANCE.md`/`COVERAGE.md` collector lists in a follow-up. The `StrykerScan` consumer repo name is a separate identifier and is untouched; the report's `Stryker Readiness` *domain chip* is generated independently in M365-Assess (`Get-CheckDomain`) and is a distinct fix noted on #968.
- **CIS M365 v6 phase-1 enrichment fields materialized in `registry.json`** (refs [#347](https://github.com/Galvnyz/CheckID/issues/347)). The v3.4.0 release shipped the schema + ingestion infrastructure for `sectionNumber`, `assessmentStatus`, `cisSafeguardsByVersion`, `defaultValue`, and `references` fields with a CHANGELOG note flagging that a `Build-CisM365Crosswalk.py` + `Build-Registry.py` rerun was needed to materialize them. That rebuild had not been committed; this commit's registry rebuild materializes the fields onto the 156 CIS M365 v6 entries that carry them.

### Documentation

- **ADR convention adopted** under `docs/adr/`. Five initial Architecture Decision Records propose durable rules surfaced by the [#399](https://github.com/Galvnyz/CheckID/issues/399) discovery report:
  - **0001** Adopt ADRs (meta — MADR-light format, location, lifecycle). **Accepted.**
  - **0002** Portal-path navigation parents are a constrained vocabulary (Entra admin center allow-list + deny-list, Pester-enforced). Proposed.
  - **0003** `hasAutomatedCheck: true` must document a mechanism in `remediation` (schema conditional; gated on a service-prefix-batched audit of the ~1,038 entries that currently claim automation without evidence). Proposed.
  - **0004** Source-of-truth precedence for portal paths (CIS-mapped: SecFrame CSV at build time; non-CIS: manual + `lastVerified`). Proposed.
  - **0005** Coverage gaps without supported Graph API (file as `hasAutomatedCheck: false` with full mappings; resolves the ENTRA-SSPR-002 false-claim and the CIS M365 v6 §5.2.4.1 gap PR [#397](https://github.com/Galvnyz/CheckID/pull/397) left behind). Proposed.

## [3.4.0] - 2026-04-30

**Theme:** Authoritative Narrative Audit & Coverage Closure. Fourteen domain pattern catalogs ([#326](https://github.com/Galvnyz/CheckID/issues/326), spikes [#327](https://github.com/Galvnyz/CheckID/issues/327)–[#340](https://github.com/Galvnyz/CheckID/issues/340)) review every existing check against authoritative Microsoft + community sources, surface coverage gaps, and propose canonical reference data files. Plus CIS M365 v6 enrichment infrastructure ([#347](https://github.com/Galvnyz/CheckID/issues/347)) with a consumer-side prose ingestion model that respects CIS SecureSuite licensing while letting members enrich locally. Additive-only release — no schema breakage.

### Changed

- **CI: skip noisy informational PR comments on doc-only PRs.** The `enrichment-metrics` and `mapping-count-regression` jobs in `.github/workflows/validate.yml` now skip when a PR doesn't touch `data/`, `scripts/`, the module manifest, or the workflows themselves. Both jobs post sticky comments via `github-actions[bot]`; previously they fired on every PR including the v3.4.0 audit-doc series, emitting identical numbers and emailing the PR author for no signal. New `changes` job uses `dorny/paths-filter@v3` to detect source-affecting changes; gating happens via `needs: changes` + `if: needs.changes.outputs.source == 'true'`. PRs that legitimately change registry / build output still get the full sticky comments — only doc-only PRs are silent now.

### Documentation

- **`docs/audits/conditional-access.md`** — first domain audit under the v3.4.0 umbrella ([#326](https://github.com/Galvnyz/CheckID/issues/326)). Resolves spike [#327](https://github.com/Galvnyz/CheckID/issues/327). Catalogs **42 canonical CA patterns** across 5 sub-domains (foundational, surface-area, external/guest, anti-pattern, modern 2024-2026), maps them against the registry's 26 existing CA-related checks, identifies **17 coverage gaps** to file as `feat:` issues, **6 narrative-refresh candidates**, and one consolidation opportunity (`ENTRA-CA-001` ↔ `CA-LEGACYAUTH-001`). Includes an AiTM defense matrix mapping CA controls to which adversary-in-the-middle phishing tradecraft they break, and a Graph endpoint detection-method appendix. Sets the methodology template for the remaining 13 v3.4.0 domain spikes.
- **`docs/audits/privileged-access.md`** — second domain audit. Resolves spike [#328](https://github.com/Galvnyz/CheckID/issues/328). Catalogs **34 canonical privileged-access patterns** across 5 sub-domains (activation hygiene, assignment hygiene, tier separation, emergency access, anti-patterns), maps them against the registry's 15 existing privileged-access checks, identifies **15 gap CheckIDs**, **3 narrative-refresh candidates**, and one structural gap: CheckID has no canonical Tier-0 role inventory, so a `data: introduce data/role-tiers.json` issue is filed to give all consumers (M365-Assess, Az-Assess, EZ-CMMC) one source of truth. Threat-pattern map covers standing-credential abuse, AiTM privilege persistence, external-tenant compromise cascading, and break-glass key compromise.
- **`docs/audits/sharepoint-onedrive.md`** — eighth domain audit. Resolves spike [#337](https://github.com/Galvnyz/CheckID/issues/337). Catalogs **30 unique patterns** across 6 sub-domains (tenant-level sharing, external user controls, site-level overrides, CA integration, OneDrive specifics, anti-patterns). Maps against the 27 existing `SPO-*` checks. Identifies **8 gap CheckIDs**, **4 narrative-refresh candidates**, and one possible **inversion bug** on `SPO-SYNC-002` (the name "Mac Sync App Enabled" sounds like it confirms Mac sync IS enabled, but the audit verdict should be checking it's RESTRICTED — worth re-reading implementation, may need to file as bug). Detection appendix documents the SPO PowerShell + Graph beta split with 8 edge cases (SharingCapability enum vs UI labels confusion, OneDrive-vs-SharePoint distinction, tenant-sharing-as-ceiling invariant, ConditionalAccessPolicy `LimitedAccess` requiring paired CA session control, sensitivity-label site protection cross-reference).
- **`docs/audits/defender-for-office.md`** — seventh domain audit. Resolves spike [#332](https://github.com/Galvnyz/CheckID/issues/332). Catalogs **31 unique patterns** across 7 sub-domains (preset adoption, anti-phishing, Safe Attachments, Safe Links, anti-malware, anti-spam, anti-patterns). Maps against the 27 existing MDO-related checks across `DEFENDER-*` and `EXO-*` namespaces. Identifies **18 gap CheckIDs** (MDO has many discrete per-property gaps), **5 narrative-refresh candidates**, and **3 namespace consolidation chores** (`DEFENDER-ANTIPHISH-001` ↔ `EXO-ANTIPHISH-001`, similar for anti-spam + malware — likely duplicates that should pick one namespace). Notes a **detection-method shift**: this is the first audit where detection lives almost entirely in Exchange Online + Security & Compliance PowerShell, not Microsoft Graph; the appendix focuses on the EXO-PS contract with 8 edge cases (policy + rule pair contract, effective-policy-per-user evaluation, preset-vs-custom reconciliation, Quarantine bit-flag semantics, etc.).
- **`docs/audits/external-collaboration.md`** — sixth domain audit. Resolves spike [#333](https://github.com/Galvnyz/CheckID/issues/333). Catalogs **17 canonical patterns** across 4 sub-domains (cross-tenant access defaults, per-partner overrides, guest user controls, federation). Maps against the registry's 8 Entra-namespace external-collaboration checks plus **3 boundary checks** (`AZ-IDENTITY-015/016/041` are Entra controls in the AZ namespace, mirroring the boundary issue surfaced in #331). Identifies **10 gap CheckIDs**, **3 narrative-refresh candidates**, **1 boundary chore** (reconcile `AZ-IDENTITY-015/016/041` with `ENTRA-GUEST-001/002/003`), and **1 namespace duplication chore** (`PBI-*` and `POWERBI-*` appear to cover the same Power BI guest/sharing controls — consolidation needed; flagged for #336 audit). Workload-side checks (SPO, Teams, EXO, Forms, Power BI) cross-referenced and deferred to their domain spikes.
- **`docs/audits/token-session-security.md`** — fifth domain audit. Resolves spike [#331](https://github.com/Galvnyz/CheckID/issues/331). Catalogs **22 canonical token + session security patterns** across 5 sub-domains (CAE coverage, sign-in frequency + session controls, Token Protection, refresh token + revocation, anti-patterns). Maps against the registry's 8 M365-scope token/session checks plus 1 boundary-issue check (`AZ-IDENTITY-039` is in the AZ namespace but governs Entra Token Protection). Identifies **9 gap CheckIDs**, **1 narrative-refresh candidate**, **2 cross-spike CheckID consolidations** (TP-Edge with #327; SP credential rotation with #328), and **1 boundary chore** (relocate `AZ-IDENTITY-039` to `ENTRA-TOKEN-PROTECTION-001`). Completes the AiTM kill-chain layered defense matrix started in #327 — token theft + session reuse stages now have explicit catalog of which controls disrupt them.
- **`docs/audits/authentication-methods.md`** — fourth domain audit. Resolves spike [#330](https://github.com/Galvnyz/CheckID/issues/330). Catalogs **23 canonical authentication methods patterns** across 5 sub-domains (strong methods deployed, onboarding readiness, weak/legacy method state, configuration nuance, anti-patterns) and maps them against the registry's 8 `ENTRA-AUTHMETHOD-*` checks plus 3 cross-domain checks. Identifies **8 gap CheckIDs**, **4 narrative-refresh candidates**, and 2 cross-spike CheckID consolidations (admin-weak-method shared with #328/#329; break-glass MFA-registered shared with #328). Threat-pattern map maps each control to the AiTM kit / push-bombing / SIM-swap / counterfeit-FIDO2 / TAP-interception tradecraft it defeats. Detection appendix documents 8 Graph endpoint edge cases, particularly `policyMigrationState` as the foundational gating signal for everything else in the auth methods picture.
- **`docs/audits/mfa-enforcement.md`** — third domain audit. Resolves spike [#329](https://github.com/Galvnyz/CheckID/issues/329). Catalogs **27 canonical MFA enforcement patterns** plus a **mechanism reconciliation guide** for the multi-mechanism (Security Defaults, per-user MFA legacy, CA-driven, MS-managed, authentication strength) overlap problem with a per-user decision tree. Maps against 16 M365-side MFA-related checks across `CA-MFA-*`, `CA-PHISHRES-*`, `ENTRA-MFA-*`, `ENTRA-AUTHMETHOD-*`, `ENTRA-PERUSER-*`, `ENTRA-SECDEFAULT-*`, `ENTRA-ADMIN-004`. Identifies **9 gap CheckIDs**, **5 narrative-refresh candidates**, **2 cross-spike CheckID consolidations** (#327 `CA-LEGACY-MFA-GRANT-001` ↔ this audit's `ENTRA-MFA-STRENGTH-ADOPTION-001`; #327 `CA-MSMANAGED-MFA-MANDATE-001` ↔ `ENTRA-MSMANAGED-MFA-001`), and one Azure-vs-M365 audit boundary chore (`AZ-IDENTITY-030` may duplicate `CA-MFA-ALL-001`). Threat map covers push-bombing, AiTM phishing, MFA registration spoofing, hybrid-mechanism gaps, cross-tenant trust abuse.
- **`docs/audits/purview.md`** — fourteenth and final domain audit, completing the v3.4.0 audit umbrella. Resolves spike [#335](https://github.com/Galvnyz/CheckID/issues/335). Catalogs **27 unique patterns** across 5 sub-domains (DLP policy coverage, sensitivity labels / MIP, retention, eDiscovery + Insider Risk, anti-patterns). Maps against the 16 existing M365-scope Purview-related checks (`PURVIEW-*`, `COMPLIANCE-*`, plus cross-domain Power BI labels). Identifies **14 gap CheckIDs** + 4 low-priority cross-spike consolidations (sensitivity-label site protection with #337, Teams labels with #340, Copilot labels with #336), **3 narrative-refresh candidates**. Final audit closes out the v3.4.0 work; the `docs/audits/purview.md` doc includes a **completion summary** — all 14 spikes resolved, with 4 cross-cutting themes surfaced for v3.5 consideration (AZ-namespace boundary, namespace duplications, canonical-data-file pattern proposing 4 new reference files, detection-method surface diversity across 5 distinct contracts).
- **`docs/audits/power-platform.md`** — thirteenth domain audit. Resolves spike [#336](https://github.com/Galvnyz/CheckID/issues/336). Surfaces an inverse-of-typical coverage finding: **too much** duplicate Power BI coverage (26 checks across `PBI-*` + `POWERBI-*` with **11 confirmed duplicate pairs** — the consolidation chore originally flagged in #333) and **zero coverage** of the broader Power Platform (Power Apps, Power Automate, Dataverse, Copilot Studio, tenant isolation, environment hygiene, DLP). Catalogs **23 unique patterns** across 6 sub-domains (tenant isolation, environment hygiene, DLP policy coverage, sharing controls, Copilot governance, anti-patterns). Identifies **17 gap CheckIDs** plus the headline **namespace consolidation chore** (11 PBI/POWERBI duplicate pairs + 3 PBI-TENANT meta-checks). Proposes a fourth **canonical data file** (`data/power-platform-connectors.json` for connector classification reference) joining the pattern from `role-tiers.json`, `microsoft-first-party-appids.json`, and `transport-rule-actions.json`. First audit where detection lives in the Power Platform admin PowerShell module (`Microsoft.PowerApps.Administration.PowerShell`) rather than Microsoft Graph; appendix documents the auth flow distinction and 8 edge cases.
- **`docs/audits/defender-for-cloud-apps.md`** — twelfth domain audit. Resolves spike [#338](https://github.com/Galvnyz/CheckID/issues/338). Catalogs **24 canonical patterns** across 5 sub-domains (app connectors, OAuth app governance, Cloud Discovery, session policies, anomaly detection + alert policies). Surfaces a **stark coverage asymmetry**: only 1 MDCA-specific check (`DEFENDER-CLOUDAPPS-001` = "is MDCA enabled") versus 27 OAuth/app-governance checks in `ENTRA-ENTAPP-*` + `ENTRA-CONSENT-*` namespaces. The audit gap list focuses on uniquely-MDCA surfaces (Cloud Discovery, session policies, anomaly detection) rather than re-cataloguing OAuth governance which is already strong at the Entra layer. Identifies **15 gap CheckIDs**, **1 narrative-refresh candidate**, and **1 cross-spike consolidation** (MDCA session policy + CA App Control grant pairing — most common MDCA misconfiguration). First audit where detection lives in a per-tenant URL endpoint (`https://<tenant>.portal.cloudappsecurity.com/api/`) rather than Graph; appendix documents the auth flow distinction and 8 edge cases.
- **`docs/audits/intune.md`** — eleventh domain audit. Resolves spike [#334](https://github.com/Galvnyz/CheckID/issues/334). Catalogs **31 unique patterns** across 6 sub-domains (compliance policy fundamentals, configuration profiles + baselines, App Protection Policies / MAM, Conditional Access integration, Autopilot + enrollment, anti-patterns). Maps against the 20 existing `INTUNE-*` checks. Identifies **11 gap CheckIDs** (largest cluster: 5 in MAM/App Protection — the most under-covered area in the existing Intune namespace), **2 narrative-refresh candidates**. 4 cross-spike CheckIDs already covered by #327's CA device-compliance / mobile-MAM checks. Detection appendix documents the Microsoft Graph `/deviceManagement` + `/deviceAppManagement` contract with 8 edge cases (per-platform `@odata.type` discrimination, most-restrictive-wins compliance evaluation, three-shape configuration model — Settings Catalog vs legacy templates vs intents, security baseline version comparison for drift detection, MAM-vs-MDM org-strategy distinction, Autopilot ESP blocking-timeout setting, Multi-Admin Approval scope configuration).
- **`docs/audits/teams.md`** — ninth domain audit. Resolves spike [#340](https://github.com/Galvnyz/CheckID/issues/340). Catalogs **30 unique patterns** across 6 sub-domains (external access/federation, B2B Direct Connect, guest access, meeting policies, app + custom integration, anti-patterns). Maps against the 20 existing `TEAMS-*` checks. Identifies **8 gap CheckIDs** (custom app sideloading restriction, E2EE meetings, federation/XTAS drift detection, shared channel creation, guest message-delete + calling controls, anonymous-meeting + lobby-bypassed combo), **3 narrative-refresh candidates**, and **3 cross-spike consolidations** (#333 B2B Direct Connect, #327/#333 guest MFA, #335 sensitivity labels). Central deliverable is an **external-surface reconciliation guide** distinguishing the four distinct external surfaces (federation, B2B Direct Connect, guest access, anonymous meeting join) that share names but have different threat models. Threat-pattern map names Midnight Blizzard / Storm-0539 Teams chat phishing tradecraft. Completes the **collaboration triad** of v3.4.0 audits — #332 (MDO content protection) + #337 (SPO file-share) + #340 (Teams chat/meeting/app).
- **`docs/audits/mail-flow.md`** — tenth domain audit. Resolves spike [#339](https://github.com/Galvnyz/CheckID/issues/339). Catalogs **27 unique patterns** across 5 sub-domains (transport rule hygiene, connector posture, accepted + remote domains, mailbox-level forwarding, anti-patterns). Maps against the 9 existing mail-flow-scope checks (`EXO-TRANSPORT-*`, `EXO-FORWARD-001`, `EXO-DIRECTSEND-001`, `EXO-AUTH-002`, `DNS-SPF-001`, `DNS-DKIM-001`, `DNS-DMARC-001`, `EXO-EXTTAG-001`). Identifies **12 gap CheckIDs**, **3 narrative-refresh candidates**, and proposes a new **`data/transport-rule-actions.json`** reference file (mirrors the canonical-data-file pattern from `data/role-tiers.json` + `data/microsoft-first-party-appids.json` proposals). Central deliverable is the **three-surface auto-forwarding reconciliation guide** — auto-forwarding to external is governed independently by Remote Domain default `AutoForwardEnabled`, outbound spam policy `AutoForwardingMode`, and per-mailbox `DeliverToMailboxAndForward`; all three must align for blocking to be effective. Threat-pattern map covers Storm-X actor server-side mailbox persistence (hidden inbox rules per Microsoft DART; MITRE T1564.008), mass external auto-forwarding from compromised account, open mail relay, header-rewrite spoofing, SMTP AUTH password spray, and DMARC-bypass spoof exfil. Detection appendix documents 11 EXO-PS cmdlets and 8 edge cases including transport rule action enum classification, per-mailbox iteration scaling, hidden-name detection, and DKIM severity reassessment recommendation.

### Added

- **CIS M365 v6 phase-1 enrichment** ([#347](https://github.com/Galvnyz/CheckID/issues/347)). Crosswalk schema bumped to **v1.2.0** with optional factual metadata fields per recommendation: `sectionNumber`, `assessmentStatus` (Manual / Automated), `cisSafeguardsByVersion` (v8 + v7 safeguards grouped by Implementation Group with `applicableIGs`), `defaultValue` (Microsoft factory state), and `references` (citation URLs). `scripts/Build-CisM365Crosswalk.py` reads these from the CIS XLSX when columns are present; `scripts/Build-Registry.py` passes them through onto each check's `frameworks.cis-m365-v6` block. `data/registry.schema.json` extended with the new optional properties + a `cisSafeguardIGBreakdown` `$def`. Pester gates added to validate shape when populated. **CIS-authored prose (Description, Rationale Statement, Impact Statement, Remediation Procedure, Audit Procedure, Additional Information) is deferred pending licensing resolution** — this PR lands the schema + ingestion infrastructure; a phase-2 PR populates prose once the CC BY-NC-SA / MIT compatibility question is answered. **User action required:** rerun `python scripts/Build-CisM365Crosswalk.py && python scripts/Build-Registry.py` against the v6 XLSX to materialize the new fields onto existing recommendations.
- **CIS M365 v6 phase-2 enrichment — consumer-side ingestion (Path A)** ([#347](https://github.com/Galvnyz/CheckID/issues/347)). After analyzing the CIS SecureSuite member terms (which forbid public redistribution per Section II.B.1: *"Customer and its Affiliates may not sell, resell, or distribute any CIS SecureSuite Product or Customized Benchmark, whether in part or in whole, on its own or as part of an offering, product or service"*) and CC BY-NC-SA 4.0 + non-member rider clause (E) (*"create any derivative work based directly on a Non-Member CIS Product or any component thereof"*), CheckID adopts a **consumer-side ingestion model** for CIS-authored prose. The public repository never carries CIS-authored content; consumers populate it locally from their own licensed XLSX. Adds: `tools/import-cis-prose.py` (consumer-side importer reading the licensed XLSX → gitignored `data/cis-m365-v6-authored.local.json`), `tools/README.md` (usage + licensing notes), `LICENSES/CIS-CONSUMER-SIDE.md` (full posture + verbatim CIS license text references), `cisAuthored` block on `frameworkMapping` in `data/registry.schema.json` (with `$defs.cisAuthoredProse` defining the 6 optional prose fields), `Build-Registry.py` merge-when-present logic, `.gitignore` exclusion of `*.local.json` and the specific path, and two Pester gates: shape validation when present + a public-build invariant that fails CI if `cisAuthored` ever appears in the public registry without the local artifact present.
- **`force-replace` override mode** in `scripts/Build-Registry.py` `apply_fw_overrides()`. Until now, `mode: "replace"` (the default) only filled when the framework key was absent — if SCF had already produced an entry, the override silently became a no-op for the controlId. The new `force-replace` mode fully discards the SCF-derived entry and rebuilds it from override data (controlId, title resolved from `framework-titles.json`, profiles, evidenceType, source, reason). Use it when SCF's mapping is wrong for a framework — e.g., SCF maps SEA-18 to SOC 2 CC2.2 but `soc2-tsc.json` classifies CC2 as `nonAutomatableCriteria`. ([#316](https://github.com/Galvnyz/CheckID/issues/316))
- **`tests/test_build_registry_overrides.py`** — pytest unit tests covering all three modes (`replace`, `append`, `force-replace`) including the case where `force-replace` has no SCF entry to discard.

### Fixed

- **`ENTRA-TOU-001` SOC 2 mapping** ([#316](https://github.com/Galvnyz/CheckID/issues/316)). Changed from `CC2.2` (Internal Communication, classified as non-automatable per `soc2-tsc.json`) to `CC5` (Control Activities — *"Security policies and procedures are in place and operating effectively"*) using the new `force-replace` mode. Terms of Use enforcement is automatable via Graph and is a textbook control activity, not an internal-communication policy review.
- **`ENTRA-PASSWORD-003` and `ENTRA-PASSWORD-004` missing NIST CSF override** ([#253](https://github.com/Galvnyz/CheckID/issues/253)). Their three peers (`-001`, `-002`, `-005`) all carried `nist-csf: PR.AA-01`; the override author got partway through the family and stopped. Added the missing override on both — the password / smart-lockout / banned-password-list controls now consistently map to PR.AA-01 (Identities and credentials are managed). Surfaced during cross-session review with M365-Assess after the v2.22.1 SOC 2 pairing test caught the analogous SOC 2 gap; this is the NIST CSF equivalent.
- **HIPAA framework taxonomy expanded beyond Security Rule** ([#325](https://github.com/Galvnyz/CheckID/issues/325)). `data/frameworks/hipaa.json` previously declared only the 5 Security Rule sections (Subpart C: §164.308–316), but `data/registry.json` references 15 distinct §164.xxx codes across three subparts. Downstream consumers (e.g. M365-Assess) rendered ~10 unmapped HIPAA rows in their breakdown panels. Added §164.306 (General Rules) plus 10 missing entries from Subpart D (Breach Notification: §164.404 / §164.408 / §164.412) and Subpart E (Privacy Rule: §164.506 / §164.508 / §164.510 / §164.512 / §164.514 / §164.530 / §164.532). Each entry now also carries a `subpart` annotation (C/D/E) so consumers can group by subpart later — sets up cleanly for the multi-axis taxonomy spike (#317). Framework `version` field updated to "Administrative Simplification (Security + Privacy + Breach Notification Rules)" to reflect the broadened scope.
- **`ENTRA-SSPR-001` mapping mismatch corrected** ([#355](https://github.com/Galvnyz/CheckID/issues/355)). Despite the CheckID and prior `name` ("Ensure 'Self service password reset enabled' is set to 'All'") suggesting SSPR enablement (CIS M365 v6 §5.2.4.1), the underlying Graph signal that downstream collectors actually read is the **MFA Registration Campaign** (`/v1.0/policies/authenticationMethodsPolicy → registrationEnforcement.authenticationMethodsRegistrationCampaign`) — a separate authentication-methods feature that nudges weaker-method users to enroll Microsoft Authenticator. Microsoft historically nested the registration-campaign config under the SSPR policy object in Graph for legacy reasons, but functionally it's MFA enrollment acceleration, not password reset. Surfaced by [Galvnyz/M365-Assess#878](https://github.com/Galvnyz/M365-Assess/issues/878). Applied "Option C" from the issue: kept the `ENTRA-SSPR-001` CheckID for backwards compatibility (deferring rename to v1.0 cross-repo contract bump infrastructure), but updated `name` ("Ensure MFA Registration Campaign is enabled to nudge users toward stronger methods"), `category` (`SSPR` → `AUTHMETHOD`), `rationale`, `impact`, `references` (Microsoft Learn registration-campaign docs), and dropped the misleading CIS M365 v6 §5.2.4.1 mapping. The CIS 5.2.4.1 SSPR coverage is now an explicit gap that a future `ENTRA-SSPR-002` (genuine SSPR enablement check) will fill.

### Changed

- **`tests/migration-3.0.Tests.ps1`** — added a `postMigrationRetargets` exemption list for the framework-overrides round-trip test. Distinguishes intentional `force-replace` re-targets (where the v2.23 controlId is no longer literally present in the registry) from accidental data loss during migration. Each entry documents the reason and references the issue number.
- **CIS M365 v6 phase-2 architecture refinement: output separation** ([#347](https://github.com/Galvnyz/CheckID/issues/347)). `scripts/Build-Registry.py` now writes the canonical `data/registry.json` **always prose-free** regardless of consumer state, and additionally writes `data/registry.local.json` (gitignored) with prose merged when the consumer artifact is present. Eliminates the previous footgun where a local rebuild would contaminate the committable diff. Downstream consumers load `registry.local.json` if it exists, falling back to `registry.json`. The Pester invariant guard fires unconditionally now (no skip path) since the canonical registry should never carry prose.

### Fixed

- **CIS M365 v6 phase-1 References URL parsing** ([#347](https://github.com/Galvnyz/CheckID/issues/347)). The CIS v6.0.1 spreadsheet stores References as colon-joined URLs with no whitespace (e.g. `https://a/foo:https://b/bar:https://c/baz`); the previous `https?://\S+` regex greedy-matched across colons and emitted one giant concatenated URL. Replaced with a `(?=https?://)` lookahead split that yields one entry per URL.
- **CIS M365 v6 phase-1 `cisControls` field removed** ([#347](https://github.com/Galvnyz/CheckID/issues/347)). The "CIS Controls" XLSX column doesn't carry top-level CIS Controls numbers — it contains structured prose (`TITLE:... CONTROL:v8 X.Y DESCRIPTION:...`) where the IDs duplicate the per-IG safeguard data already captured in `cisSafeguardsByVersion`, and the title/description sub-fields are CIS-authored prose subject to the licensing constraints. Removed the redundant + licensing-risky `cisControls` array from the schema; consumers can compute top-level CIS Controls numbers from the safeguard IDs if needed.
- **24 stale CIS M365 v6.0 recommendation IDs reconciled to v6.0.1** ([#352](https://github.com/Galvnyz/CheckID/issues/352)). After phase-1 enrichment landed, 24 of 180 CIS-mapped checks failed to pick up `sectionNumber` / `assessmentStatus` / `cisSafeguardsByVersion` / `references` because their `cisM365ControlId` referenced v6.0 numbering that CIS reorganized in v6.0.1. **11 renumbered** by title-match against the v6.0.1 crosswalk (e.g. `EXO-DKIM-001` 4.4 → 2.1.9, `INTUNE-SECURITY-001` 6.1 → 4.1, `PBI-TENANT-001` 8.1 → 9.1.8). **13 had their `cis-m365-v6` mapping removed** because v6.0.1 no longer covers the surface (no Forms-respond/collaborate controls, no PIM activation policy details, no audit-policy / Secure Score / Windows Update / SPO scripting / Teams guest-access controls — Intune-specific items moved to a separate Intune Benchmark and Power BI items consolidated in section 9). New Pester gate `#352 every cis-m365-v6.controlId resolves to a recommendation # in data/cis-m365-crosswalk.json` prevents regression.

## [3.0.0] - 2026-04-25

**Theme:** Schema Foundation — provenance + structured remediation. **BREAKING CHANGE.** Consumers must update their renderers; see `docs/SCHEMA-MIGRATION-3.0.md`.

### Breaking changes

- **`remediation` is now a structured object, not a string.** Channels: `powershell`, `portal`, `graph`, `cli`, `notes`. Null channels are omitted, not stored as null. At least one channel is always present.
- **`data/framework-overrides.json` deleted.** Its 95 override entries (119 mappings total) moved onto each check's `frameworks.<id>` with `source: "manual-override"` provenance.
- **`data/effort-overrides.json` deleted.** Its 59 override entries moved onto each check's `effort` object. The previously-stripped `_rationale` annotations are now preserved as `effort.overrideReason`.
- **Schema-strict gate now requires `impactRating` and `remediation` per check** (already enforced informally in v2.23.0; now explicit in `data/registry.schema.json`).

### Added

- **Per-mapping provenance** ([#260](https://github.com/Galvnyz/CheckID/issues/260)). Optional `source` + `reason` fields on every framework mapping. `source` enum: `scf-derived` (default if absent), `manual-override`, `cis-paraphrased`, `stig-manual`, `eidsca-crosswalk`.
- **`effort.overrideReason`** ([#263](https://github.com/Galvnyz/CheckID/issues/263)). Free-text rationale preserved on the 59 hand-overridden effort entries.
- **Migration round-trip CI gate** ([#266](https://github.com/Galvnyz/CheckID/issues/266)). New `tests/migration-3.0.Tests.ps1` validates that every override-file entry survives onto the corresponding check post-migration with correct provenance.
- **Consumer migration helper** ([#265](https://github.com/Galvnyz/CheckID/issues/265)):
  - `ConvertTo-LegacyRemediationString` cmdlet in `CheckID.psm1` — backward-compat bridge that reconstructs a v2.x string from a v3.0 structured object. Emits a deprecation warning once per session. **Slated for removal in v3.3.0** ([#295](https://github.com/Galvnyz/CheckID/issues/295)).
  - `tools/migrate-checkid-3.0.ps1` — PowerShell port of the parser, converts a v2.x registry to v3.0 shape locally for testing.
- **Migration documentation** ([#267](https://github.com/Galvnyz/CheckID/issues/267)). `docs/SCHEMA-MIGRATION-3.0.md` — what changed, before/after JSON, PowerShell consumer guide, provenance usage, migration checklist, removal timeline.
- **One-shot migration scripts** (committed for reproducibility/audit, not used in regular builds):
  - `scripts/Migrate-Overrides-3.0.py` — inlined override files into source files
  - `scripts/Parse-Remediation-3.0.py` — heuristic parser that converted 1,105 string remediations into structured shape

### Changed

- **`scripts/Build-Registry.py`** — `apply_fw_overrides()` and `derive_effort()` take per-check inline override data (previously: global lookup dicts). `load_effort_overrides()` removed. `load_az_assess_source_checks()` passes through new inline override fields. Transient build-time fields stripped from check_obj before write to satisfy `additionalProperties: false`.
- **Replace-mode override semantics**: when an override entry's framework key already exists from SCF derivation, the entry is now still tagged with `source: "manual-override"` to preserve the curator's deliberate intent. Pre-v3.0, replace-mode was a no-op fallback when SCF produced the same key.
- **`tests/registry-integrity.Tests.ps1`** — replaced the now-stale "framework-overrides.json has no duplicate keys" test with a registry-wide checkId uniqueness check (the same bug class, surfaced in the right place post-migration).

### Channel distribution after parse

Of 1,105 checks with structured remediation:
- portal: 898
- portal + cli: 69 (Azure with `az` alternative)
- powershell + portal: 53 (Entra/SPO/EXO with both)
- notes-only: 75 (6.8%; legitimate prose-only remediation like "Connect to Exchange Online and verify…")
- powershell-only: 9
- graph: 1

Closes #260, #261, #262, #263, #264, #265, #266, #267.

## [2.23.0] - 2026-04-25

**Theme:** Silent-Loss Prevention. CI hardening makes the v2.22.0-class data-loss bug structurally impossible. Plus framework metadata contract and release channels for downstream consumers.

### Added

- **Duplicate-key CI gate** ([#254](https://github.com/Galvnyz/CheckID/issues/254)). New `scripts/Validate-NoDuplicateKeys.py` rejects any `data/*.json` containing duplicate object keys; mirrored as a Pester gate. Hard-fails CI under the *Validate Python Scripts* job. Closes the bug class that lost 4 framework overrides in v2.22.0.
- **Mapping-count regression gate** ([#255](https://github.com/Galvnyz/CheckID/issues/255)). New `scripts/Compare-MappingCounts.py` compares per-framework mapping counts against `main` and fails CI when any framework drops more than 2%. Override via `ALLOW_MAPPING_DROP=<framework>` PR label. Posts a sticky PR comment with the delta table even when passing. Catches the v2.22.0 AZ-enrichment bug class where ~400 mappings were silently dropped across 26 AZ-* checks.
- **Schema-strict validation** ([#256](https://github.com/Galvnyz/CheckID/issues/256)). `data/registry.schema.json` now requires `impactRating` and `remediation` per check. All 1,105 production checks already populate both — this codifies the existing contract.
- **Enrichment metrics PR comment** ([#257](https://github.com/Galvnyz/CheckID/issues/257)). New `scripts/Compute-EnrichmentMetrics.py` computes per-framework rationale/impact/references population %, posts a sticky comment with delta vs `main`. Informational only — the hard release-gate for Critical/High enrichment lands in v3.2.0 ([#281](https://github.com/Galvnyz/CheckID/issues/281)).
- **Build-Registry defense-in-depth guards** ([#258](https://github.com/Galvnyz/CheckID/issues/258)). Module-level `_strict_load_json` helper used by all 7 input JSON loads; pre-write schema validation refuses to write a malformed registry locally; final affirmation line `[OK] N checks, M frameworks, 0 dup-key violations, schema validated.` Honest reporting — says "SKIPPED" if `jsonschema` isn't installed.
- **Data quality guarantees doc** ([#259](https://github.com/Galvnyz/CheckID/issues/259)). New `docs/data-quality-guarantees.md` — one-page statement of what CI enforces, what's tracked but not gated, what's planned for future milestones, plus consumer guidance on safe assumptions and defensive coding. Linked from `README.md`.
- **Framework metadata JSON Schema** at `data/frameworks.schema.json` (mirrors the `data/registry.schema.json` convention). Validates the 20 framework metadata files under `data/frameworks/` for required fields (frameworkId, label, version, totalControls, registryKey, csvColumn, displayOrder, scoring) and enforces the known scoring methods. Wired into `validate.yml`.
- **Release channels** for downstream consumers. `notify-downstream.yml` emits `"channel": "stable"` on tag push (existing behavior, now labeled). New `notify-downstream-preview.yml` emits `"channel": "preview"` on every push to `main` that touches registry data. Consumers declare their channel; preview-channel consumers track main HEAD, stable-channel consumers track tagged releases.
- **EZ-CMMC** added to the downstream dispatch list (stable + preview).

### Changed

- `data/registry.schema.json` `$defs/check.required` extended to include `impactRating` and `remediation`.
- `scripts/Build-Registry.py` reorganized: `_strict_load_json` helper at module level replaces the local `_reject_duplicates` function that previously guarded only `framework-overrides.json`.

### Test infrastructure

- 9 new Pester test files / helpers (+38 tests total): `duplicate-keys.Tests.ps1`, `mapping-counts.Tests.ps1`, `schema-strict.Tests.ps1`, `enrichment-metrics.Tests.ps1`, `build-registry-guards.Tests.ps1` plus their fixtures under `tests/fixtures/`.

Closes #254, #255, #256, #257, #258, #259.

## [2.22.1] - 2026-04-24

### Fixed

- **`framework-overrides.json` duplicate-key silent data loss.** 4 check IDs
  (`ENTRA-AUTHMETHOD-004`, `ENTRA-PASSWORD-002`, `ENTRA-PASSWORD-003`,
  `ENTRA-PASSWORD-005`) had two override entries each; `json.load` kept only
  the last, silently discarding the first. Merged the pairs. Restores
  `soc2=CC6.1` on `ENTRA-PASSWORD-003` (flagged by M365-Assess CI) plus
  three lost `nist-csf=PR.AA-*` overrides.
- **AZ-`*` checks with hardcoded `cmmc` lost all SCF-derived frameworks.** The
  AZ enrichment path in `Build-Registry.py` skipped derivation whenever any
  hardcoded framework existed, leaving 26 AZ-`*` checks with only their single
  hardcoded mapping. Fix: union derived + hardcoded, hardcoded wins on
  collision so custom CMMC titles stay. Adds ~400 previously-missing
  framework mappings (nist-800-171, soc2, fedramp, hipaa, pci-dss, etc.).
- **`framework-overrides.json` now applies to AZ-`*` checks too.** The override
  pass previously ran only in the SCF-driven check-building path. Refactored
  into `apply_fw_overrides()` helper and invoked from both paths.
- **Added 9 AZ-`*` overrides** (`AZ-AKS-001`, `AZ-DEFENDER-001`/`002`,
  `AZ-GOVERNANCE-001`, `AZ-IDENTITY-002`/`003`, `AZ-KEYVAULT-001`/`002`/`003`)
  to close the `nist-800-171` and `soc2` gaps surfaced by post-fix scans.

### Added

- **Load-time guard** in `Build-Registry.py`: `framework-overrides.json` is
  parsed with an `object_pairs_hook` that raises `ValueError` on any duplicate
  key. Makes the v2.22.0 dup-key bug structurally impossible to recur.
- **Pester consistency tests** (framework pairing rules):
  - no duplicate check-id keys in `framework-overrides.json`
  - every CMMC-mapped check also has a `nist-800-171` mapping (CMMC L2
    practice IDs are literally NIST 800-171 controls)
  - every check mapping to NIST 800-53 AC/AU/IA/SC/SI families also has a
    SOC 2 mapping (mirrors M365-Assess's downstream consistency gate)

Closes #251 (typo fix confirmed shipped in v2.22.0; no regression).

## [2.22.0] - 2026-04-24

### Changed

- **Breaking (data semantics):** `frameworks.cmmc.profiles` now uses identity
  semantics — it lists only the levels whose tokens appear in `controlId`
  (e.g. `IA.L2-3.5.5` → `["L2"]`), not the cumulative superset
  (`["L1","L2"]`). Closes #248. Registry regenerated: 790 previously-uniform
  `[L1,L2]` entries are now `[L2]`; `[L2,L3]` is now representable (was
  impossible before). Downstream consumers that filtered by profile should
  review their logic.
- **Versioning policy:** `CheckID.psd1` `ModuleVersion` and `registry.json`
  `schemaVersion` are now pinned to each other, and both track the release
  tag. CI (Pester test in `tests/registry-integrity.Tests.ps1` and
  `scripts/Test-RegistryData.ps1`) fails if they diverge. Reconciles
  historical drift where tags reached v2.21.0 while these fields lagged at
  2.6.0 / 2.2.0. See VERSIONING.md.

## [2.6.0] - 2026-04-17

### Added

- 4 new CMMC L2 checks (Phase 4 — all remaining M365-assessable gaps), confirmed feasible via spike research:
  - `INTUNE-VPNCONFIG-001` — Prevent VPN Split Tunneling on Managed Devices (SC.L2-3.13.7 / CFG-03.4)
  - `INTUNE-WIFI-001` — WiFi Enterprise Authentication and Encryption (AC.L2-3.1.16 + AC.L2-3.1.17 / NET-15.1)
  - `CA-REMOTEDEVICE-001` — Remote Access Enforces Device Compliance via CA Policy (AC.L2-3.1.13 / NET-14.2)
  - `INTUNE-REMOTEVPN-001` — Always-On VPN for Managed Remote Access Routing (AC.L2-3.1.14 / NET-14.3)
- `docs/cmmc-l2-coverage-audit.md` — formal audit table for all 110 CMMC L2 practices with M365 vs EZ-CMMC disposition
- Override append mode in `Build-Registry.py` — `mode: "append"` in `framework-overrides.json` entries now merges controlIds into existing framework mappings (backwards-compatible; default behavior unchanged)

### Fixed

- `ENTRA-ADMINROLE-SEPARATION-001` CMMC mapping now correctly includes `SC.L2-3.13.3` alongside SCF-derived `AC.L2-3.1.5;AC.L2-3.1.6`, using the new override append mode

### Changed

- Registry: 302 → **306 checks** (+4)
- CMMC coverage: 295 → **299 checks** (+4); **83 of 107 L2 practices now covered**
- All remaining 24 L2 gaps are formally documented as EZ-CMMC handoff or out-of-scope (no M365-assessable L2 practices remain unaddressed)

## [2.5.0] - 2026-04-17

### Added

- 10 new CMMC L2 checks (Sprint 1 + Sprint 2 of Phase 3 continuation), closing assessable gaps from the Phase 3 coverage audit
  - `COMPLIANCE-COMMS-001` — Communication Compliance Policies Enabled (MON-01.3)
  - `COMPLIANCE-DLP-003` — DLP Policies Cover Exchange and SharePoint/OneDrive (NET-03.5)
  - `COMPLIANCE-LABELS-002` — Auto-Sensitivity Labeling Policies Configured (DCH-04.1)
  - `INTUNE-REMOVABLEMEDIA-001` — Removable Media Blocked on Managed Devices (DCH-10 / MP.L2-3.8.7)
  - `ENTRA-ADMINROLE-SEPARATION-001` — Admin Accounts Separated from Daily-Use Accounts (IAC-21.2 / SC.L2-3.13.3)
  - `ENTRA-CA-SESSIONFREQ-001` — CA Sign-In Frequency Enforcement (NET-07 / SC.L2-3.13.9)
  - `INTUNE-MOBILECODE-001` — PowerShell Execution Policy Restriction (END-10 / SC.L2-3.13.13)
  - `ENTRA-SESSIONAUTH-001` — Legacy Auth Block / Session Authenticity (NET-09 / SC.L2-3.13.15)
  - `SPO-CUIACCESS-001` — SharePoint External Sharing CUI Access Restriction (DCH-03 / MP.L2-3.8.2)
  - `BACKUP-ENABLED-001` — M365 Backup Protection for Backup CUI (BCD-11.4 / MP.L2-3.8.9)
- 5 CMMC framework overrides in `framework-overrides.json` for practices with no SCF→CMMC DB mappings (SC.L2-3.13.9/13/15, MP.L2-3.8.2/9)
- 10-spike M365 API feasibility research for Phase 3 gap candidates — 5 confirmed assessable, 5 documented as out-of-scope (network/OS/physical/procedural controls)

### Changed

- Registry: 292 → **302 checks** (+10)
- CMMC coverage: 285 → **295 checks** (+10)

## [2.1.0] - 2026-03-23

### Added

- `data/framework-overrides.json` — manual framework mappings for 59 checks where SCF lacks coverage (NIST CSF 2.0 and SOC 2 gaps)
- HIPAA HICP frameworks (Small/Medium/Large Practice) added to `scf-framework-map.json`
- Parent control fallback in `Build-Registry.py` — sub-controls (e.g., IAC-21.3) inherit parent (IAC-21) framework mappings when missing

### Changed

- All 15 frameworks now meet or exceed v1.1.0 coverage levels — zero regressions
- Framework coverage improvements vs v2.0.0:
  - HIPAA: 84 → 203 (+119, via HICP frameworks)
  - NIST CSF: 124 → 207 (+83, via parent fallback + overrides)
  - SOC 2: 202 → 222 (+20, via overrides)
  - MITRE ATT&CK: 187 → 213 (+26, via parent fallback)
  - ISO 27001: 193 → 210 (+17, via parent fallback)
  - CIS Controls: 174 → 199 (+25, via parent fallback)
  - Essential Eight: 82 → 103 (+21, via parent fallback)
  - CMMC: 206 → 215 (+9, via parent fallback)
  - PCI DSS: 205 → 213 (+8, via parent fallback)
- Updated all documentation for current coverage numbers

## [2.0.0] - 2026-03-22

### Added

- **SCF as source of truth**: Every check now has a required `scf{}` object with primaryControlId, domain, controlName, controlDescription, maturityLevels (CMM 0-5), assessmentObjectives, risks, and threats
- `Build-Registry.py` — new Python build script that queries SCF SQLite database directly
- `Build-ScfMigration.py` — one-time migration script bridging NIST 800-53 → SCF
- `data/scf-check-mapping.json` — new source of truth for check → SCF assignments (222 checks)
- `data/scf-framework-map.json` — configurable mapping of SCF framework IDs to CheckID keys
- `tests/scf-mapping.Tests.ps1` — 7 new SCF consistency tests
- `Get-ScfControl` cmdlet — returns SCF metadata for a check
- `Search-CheckByScf` cmdlet — search by SCF control ID or domain
- `-ScfId` and `-ScfDomain` parameters on `Search-Check`
- EU GDPR framework (8 checks) — 15th framework
- `impactRating.scfWeighting` field

### Removed

- `data/framework-mappings.csv` — replaced by SCF database queries
- `data/check-id-mapping.csv` — replaced by `scf-check-mapping.json`
- `data/standalone-checks.json` — absorbed into `scf-check-mapping.json`
- `data/derived-mappings.json` — all frameworks now derived directly from SCF
- `scripts/Build-DerivedMappings.py` — logic absorbed into `Build-Registry.py`
- `scripts/Import-NistBaselines.ps1` — NIST baselines derived from SCF

### Changed

- **Schema version**: 1.1.0 → 2.0.0 (breaking: new required `scf` field)
- **Module version**: 1.3.0 → 2.0.0 (new cmdlets, 9 exports)
- All framework mappings now derived from SCF database instead of manual CSVs
- CIS M365, CISA ScuBA, and STIG carried as manual overlays (not in SCF)
- Check sort order: SCF domain → SCF ID (was CIS section order)
- Registry `generatedFrom` references SCF sources
- Framework coverage changes (SCF-authoritative mappings): FedRAMP +55, CMMC +51, PCI DSS +50, GDPR +8, Essential Eight +25, CIS Controls +28
- ISO 27001 now includes ISO 27002 (Annex A controls) from SCF
- HIPAA uses both Administrative Simplification and Security Rule from SCF
- CI workflows updated for SCF-based validation

## [1.3.0] - 2026-03-20

### Added

- 8 CA coverage gap analysis checks: CA-COVERAGE-001..008 (#80)
- 3 API permission severity checks: ENTRA-APPS-002..004 (#81)
- 5 enhanced PIM checks: ENTRA-PIM-006..010 (#82)
- 7 Entra security checks: ENTRA-APPS-005..006, ENTRA-APPREG-002..003, ENTRA-ADMIN-004, ENTRA-GROUP-004..005 (#83)
- Essential Eight framework mappings for all 23 new checks
- Cross-repo CI workflows for SecFrame → CheckID → downstream cascade (#97)

### Removed

- All 94 MANUAL-CIS entries removed from the registry (222 checks total)
- `supersededBy` field removed from all registry entries (was on 81 checks)
- `SupersededBy` column removed from CSV data files
- `tests/search-registry.Tests.ps1` deleted
- PSGallery publishing infrastructure (#94)

### Changed

- 14 former MANUAL-CIS checks converted to proper `{SERVICE}-{AREA}-{NNN}` identifiers
- `Import-ControlRegistry.ps1`, `Search-Registry.ps1`, and `Show-CheckProgress.ps1` removed — superseded by module cmdlets (`Get-CheckRegistry`, `Search-Check`, `Get-CheckAutomationGaps`) (#85)
- Reconciled 53 downstream checks into registry (#95)

## [1.2.0] - 2026-03-17

### Added

- Framework definition JSONs for all 14 frameworks with unified schema
  - 4 existing definitions updated with `registryKey`, `csvColumn`, `displayOrder`, and `colors` fields
  - 7 new coverage-scored frameworks: NIST CSF 2.0, ISO 27001:2022, DISA STIG, PCI DSS v4.0.1, CMMC 2.0, HIPAA, CISA SCuBA
  - 3 derived frameworks: CIS Controls v8.1, FedRAMP Rev 5, MITRE ATT&CK v10
- `tests/framework-definitions.Tests.ps1` with comprehensive schema validation (158 new tests)
- `totalControls` field to SOC 2 (11) and Essential Eight (24) definitions
- Profile-level `colors` for CIS L2 and NIST 800-53 High/Privacy profiles
- Light and dark theme color support for all framework tags

### Changed

- Updated `CheckID.psd1` FileList to include all 14 framework definition files

## [1.1.0] - 2026-03-14

### Added

- `Get-FrameworkCoverage` cmdlet for framework-level coverage reporting
- Hash-indexed `Get-CheckById` for O(1) lookups
- Essential Eight (ASD) framework definition

### Fixed

- HIPAA encoding corruption in registry data
- Missing framework files in module FileList

## [1.0.0] - 2026-03-09

### Added

- Initial release with 233 security configuration checks
- 14 compliance framework mappings (CIS, NIST 800-53, NIST CSF, ISO 27001, DISA STIG, PCI DSS, CMMC, HIPAA, CISA SCuBA, SOC 2, Essential Eight, CIS Controls v8, FedRAMP, MITRE ATT&CK)
- `Get-CheckRegistry`, `Get-CheckById`, `Search-Check`, `Test-CheckRegistryData` cmdlets
- JSON Schema validation for registry.json
- CI pipeline with Python build script validation
