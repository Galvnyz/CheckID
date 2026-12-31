# CheckID architecture

How the registry is built, what is in it, and how it reaches the tools that use it.

<!-- facts:version -->
Registry schema **3.10.0**, contract **1.1.0**, built from SCF 2026.1.
<!-- /facts -->

## Overview

```mermaid
flowchart LR
    subgraph secframe["SecFrame (private)"]
        XLSX["SCF spreadsheet"] --> DB[("scf.db")]
    end
    subgraph checkid["CheckID"]
        SRC["Source files in data/"] --> BUILD["Build-Registry.py"]
        BUILD --> REG[("registry.json")]
        REF["Reference data<br/>and rule catalogs"]
    end
    subgraph consumers["Consumers"]
        A["M365-Assess"]
        Z["Az-Assess"]
        E["EZ-CMMC"]
        R["M365-Remediate"]
        S["StrykerScan"]
    end
    DB --> BUILD
    REG -->|release tag| consumers
    REF -->|release tag| consumers
```

SecFrame holds framework documents that may not be published. CheckID takes control IDs and titles from it, never benchmark text.

## Build

```mermaid
flowchart TB
    M["scf-check-mapping.json<br/>Microsoft 365 checks"] --> B
    Z["az-assess-source-checks.json<br/>Azure and Windows checks"] --> B
    F["scf-framework-map.json<br/>which SCF frameworks"] --> B
    T["framework-titles.json"] --> B
    X["cis-*-crosswalk.json, eidsca-crosswalk.json<br/>details for direct mappings"] --> B
    D[("scf.db")] --> B
    B["Build-Registry.py"] --> R[("registry.json")]
    L["cis-*-authored.local.json<br/>only on a CIS member's computer"] -.-> B
    B -.-> P[("registry.local.json<br/>with CIS text, never committed")]
    R --> V["Schema, quality checks, tests"]
    R --> C["check_contract_bump.py"]
    R --> G["Build-DocFacts.py<br/>numbers in the docs"]
```

For each check the build does this:

1. Reads the check from its source file. Duplicate keys in the JSON stop the build.
2. Adds the SCF control: domain, text, weight, maturity levels, assessment objectives, risks and threats.
3. Derives the framework mappings from the SCF control, or from its parent when SCF maps only that.
4. Adds the direct mappings: CIS, SCuBA, STIG and EIDSCA.
5. Applies `frameworkOverrides` from the check and marks those mappings with `source` and `reason`.
6. Calculates `effort`, applies `effortOverride`, and derives `blastRadius` and `tags`.
7. Keeps `contractVersion` from the registry that is there. A person or `check_contract_bump.py --write` moves it.
8. Validates the result against the schema and writes it, sorted by SCF domain.

CIS text goes into `registry.local.json` and never into `registry.json`. [LICENSES/CIS-CONSUMER-SIDE.md](../LICENSES/CIS-CONSUMER-SIDE.md) explains why, and a test fails if the public file ever holds it.

## A check

```mermaid
flowchart LR
    K["checkId, name, category,<br/>collector, licensing"] --> W["Why: rationale, impact,<br/>references, contentSource"]
    K --> S["scf: control, domain,<br/>objectives, risks, threats"]
    K --> F["frameworks: controlId, title,<br/>profiles, source, reason"]
    K --> I["impactRating, blastRadius"]
    K --> H["How: remediation by channel,<br/>effort"]
```

[SCHEMA.md](../SCHEMA.md) describes every field.

<!-- facts:domains -->
```mermaid
pie title Checks by SCF domain
    "Identity and Access Management (IAC)" : 358
    "Configuration Management (CFG)" : 256
    "Network Security (NET)" : 138
    "Monitoring (MON)" : 137
    "Cryptography (CRY)" : 129
    "Endpoint Security (END)" : 73
    "Business Continuity and Disaster Recovery (BCD)" : 19
    "Data Classification and Handling (DCH)" : 14
    "Other (14 domains)" : 32
```
<!-- /facts -->

## From one control to many frameworks

```mermaid
flowchart LR
    C["ENTRA-ADMIN-001"] --> P["SCF IAC-21.3"]
    C --> A["Additional SCF controls"]
    P --> N["NIST 800-53, FedRAMP,<br/>CMMC, ISO 27001, ..."]
    P -.->|no mapping| Q["Parent IAC-21"] --> N
    A --> N
    C --> D["CIS Microsoft 365, SCuBA,<br/>STIG, EIDSCA"]
    O["frameworkOverrides"] -.->|corrects| N
```

## Contract with the consumers

`contractVersion` says whether a consumer can still read the registry. CI compares each pull request with `main` and fails when the version has not moved far enough. Consumers pin the major part and run a gate in their own CI.

```mermaid
sequenceDiagram
    participant PR as Pull request
    participant CI as CheckID CI
    participant M as main
    participant C as Consumer
    PR->>CI: registry.json changes
    CI->>CI: major, minor or patch?
    CI-->>PR: fails if contractVersion is too low
    PR->>M: merge
    M->>C: checkid-contract-bump (major only)
    C->>C: opens a migration issue
    Note over C: The contract gate keeps the old<br/>registry until the pin moves
```

[CROSS-REPO-CONTRACTS.md](CROSS-REPO-CONTRACTS.md) has the rules.

## Release

```mermaid
sequenceDiagram
    participant S as SecFrame
    participant K as CheckID
    participant C as Consumers
    S->>K: secframe-updated
    K->>K: rebuild, validate, open a pull request
    Note over K: A person reviews, merges and tags
    K->>C: checkid-released
    C->>C: fetch the tag, open a pull request
```

The events need a GitHub App. [REFERENCES.md](../REFERENCES.md#secrets) says how to set it up. Without it, a person starts the sync workflow in the consumer.

## Reading a tenant

This is the job of the consumers. The registry does not say which API call answers a check. [CONSUMER-GUIDE.md](CONSUMER-GUIDE.md) covers the five services that a tool has to read (Microsoft Graph, Exchange Online PowerShell, Security & Compliance PowerShell, the Defender for Cloud Apps API, and the Power Platform and Fabric admin APIs). The [audits](audits) say per product area which data answers which question.

## PowerShell module

| Cmdlet | What it does |
|---|---|
| `Get-CheckRegistry` | All checks. `-ExcludeDeprecated` leaves out the replaced ones |
| `Get-CheckById` | One check |
| `Search-Check` | Checks by framework, control ID, keyword or SCF control |
| `Get-ScfControl` | The SCF part of a check |
| `Search-CheckByScf` | Checks by SCF control or domain |
| `Get-FrameworkCoverage` | Checks per framework |
| `Get-CheckAutomationGaps` | Checks that need a person |
| `Export-ComplianceMatrix` | Spreadsheet with one column per framework |
| `Test-CheckRegistryData` | Data quality checks |
| `ConvertTo-LegacyRemediationString` | Turns `remediation` into text, as in 2.x. Will be removed in v4.0.0 |
