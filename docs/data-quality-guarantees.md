# Data quality guarantees

What CI enforces about `data/registry.json`, what it only measures, and what you can rely on.

<!-- facts:version -->
Registry schema **3.10.0**, contract **1.1.0**, built from SCF 2026.1.
<!-- /facts -->

## What CI enforces

A pull request that breaks one of these cannot pass.

| Guarantee | Where it is checked |
|---|---|
| The registry matches its [JSON Schema](../data/registry.schema.json), with every required field | *Validate registry against JSON Schema*, and `Build-Registry.py` before it writes |
| `schemaVersion` equals `ModuleVersion` | `tests/registry-integrity.Tests.ps1` |
| `contractVersion` moves as far as the change needs | *Contract bump* (`scripts/check_contract_bump.py`) |
| No JSON file in `data/` has a duplicate key | `scripts/Validate-NoDuplicateKeys.py` |
| No framework loses more than 2% of its mappings. The label `ALLOW_MAPPING_DROP=<framework>` allows it | *Mapping Count Regression* |
| Critical and High checks do not lose their rationale or impact: at most 0.5 points. The label `ALLOW_ENRICHMENT_DROP` allows it | *Enrichment Metrics* |
| A check with `rationale` or `impact` says who wrote them (`contentSource`) | JSON Schema |
| Every Critical and High check has a rationale, an impact and two references, or is marked as a placeholder | `tests/test_content_checks.py` |
| No text looks like copied CIS prose, and `cisAuthored` is absent | `scripts/Validate-NoCisProse.py`, `tests/registry-integrity.Tests.ps1` |
| `deprecatedFor` points to a current check that has the same benchmark mappings | `tests/namespaces.Tests.ps1` |
| Portal paths use one name per portal | `tests/portal-paths.Tests.ps1` |
| Numbers, tables and the example check in the docs match the registry | `scripts/Build-DocFacts.py --check` |

## What CI measures

<!-- facts:content -->
| Group | Checks | Rationale and impact | Two or more references | Reviewed by a person |
|---|---:|---|---|---|
| All checks | 1,156 | 80% | 80% | 0% |
| Critical and High severity | 702 | 100% | 100% | 0% |
| Microsoft 365 | 342 | 100% | 100% | 0% |
| Azure and Windows Server | 814 | 72% | 72% | 0% |
<!-- /facts -->

- **Content.** A comment on each pull request shows these numbers and the change since `main`, also per framework.
- **Links.** A comment appears when a pull request adds a link that does not work. A broken link does not stop a pull request, because a site can be down for a moment.
- **Every week** the issue "Weekly content report" gets new numbers and a test of all links.

## For consumers

### You can rely on

- Every check has all fields that [SCHEMA.md](../SCHEMA.md#check) marks as required, and at least one framework.
- `remediation` is an object with at least one channel.
- A Critical or High check has a `rationale`, an `impact` and at least two `references`, or says `placeholder`.
- `contractVersion` tells you when something you use was removed.

### Be ready for

- **Missing texts.** Medium and Low checks for Azure and Windows often have no `rationale`, `impact` or `references`.
- **`contentSource: "placeholder"`.** Nobody has written the texts yet. Show the references, or a line such as "Explanation not written yet".
- **`contentSource: "llm-drafted"`.** No person has reviewed the texts. Say so where it matters, for example in a report that goes to an auditor.
- **New frameworks, checks and values.** Ignore what you do not know.

### Pin a release

The registry on `main` changes often. Use a release tag, and add the [contract gate](consumer-guide/contract-gate.md).

## When something is wrong

If the registry breaks a guarantee on this page, open an issue with the check ID, what you expected and what you found. That is a bug.
