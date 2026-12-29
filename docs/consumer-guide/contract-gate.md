# Contract gate

[Back to the consumer guide](../CONSUMER-GUIDE.md)

A tool that reads the CheckID registry can stop working when CheckID removes something. The gate finds that in the tool's own CI, before the new registry is merged. [CROSS-REPO-CONTRACTS.md](../CROSS-REPO-CONTRACTS.md) says what counts as a removal.

## Set it up

**1. Add the pin file** `.github/checkid-contract.yml`:

```yaml
# The CheckID contract that this tool was written for
pinnedMajor: 1
registryPath: controls/registry.json
```

**2. Add the workflow** `.github/workflows/checkid-contract.yml`:

```yaml
name: CheckID contract
on:
  pull_request:
    paths:
      - controls/registry.json
      - .github/checkid-contract.yml
permissions:
  contents: read
jobs:
  contract-gate:
    uses: Galvnyz/CheckID/.github/workflows/consumer-contract-gate.yml@main
```

**3. Open a pull request** that changes one of these files. The job "CheckID contract fits the pin" has to pass.

## Settings of the pin file

| Setting | Required | Meaning |
|---|---|---|
| `pinnedMajor` | yes | The major contract version that the tool was written for |
| `registryPath` | one of these two | Path of the registry in your repository |
| `checkidRef` | one of these two | Tag, branch or commit of CheckID to read the registry from |
| `allowMinorAhead` | no, `true` | `false` also stops a registry with a higher minor version |
| `pinnedMinor` | with `allowMinorAhead: false` | The highest minor version to accept |

Which one to use:

| Your tool | Pin file |
|---|---|
| Has a copy of `registry.json` | `registryPath` with the path of the copy |
| Uses a submodule | `registryPath: lib/CheckID/data/registry.json`, and `submodules: true` in the workflow |
| Downloads the registry from a release | `checkidRef: v4.0.0` |
| Downloads it from a commit | `checkidRef:` with the full SHA |
| Follows `main` | `checkidRef: main`. Run the workflow every day too, because the registry changes without a pull request on your side |

For a submodule:

```yaml
jobs:
  contract-gate:
    uses: Galvnyz/CheckID/.github/workflows/consumer-contract-gate.yml@main
    with:
      submodules: true
```

A private repository can call the workflow too, because CheckID is public.

## When it fails

| Message | What to do |
|---|---|
| "The registry has contract 2.0.0 and this repository is written for 1.x" | Make the changes in the migration issue, then set `pinnedMajor: 2` in the same pull request |
| "older than the pinned 2.x" | Take a newer CheckID release |
| "the pin allows up to 1.3" | Look at what was added, then raise `pinnedMinor` |
| "from before the contract" | The registry is from CheckID 2.x. Take v3.0.0 or later |

Do not raise the pin only to make the job pass. It is the one place that says someone has looked.

## Open a migration issue automatically

CheckID sends an event when a new major version is merged. This workflow turns it into an issue that lists every change:

```yaml
name: CheckID contract bump
on:
  repository_dispatch:
    types: [checkid-contract-bump]
  workflow_dispatch:
    inputs:
      prev-ref:
        description: CheckID tag or commit before the change
        required: true
      new-ref:
        description: CheckID tag or commit with the change
        required: true
permissions:
  contents: read
  issues: write
jobs:
  migrate:
    uses: Galvnyz/CheckID/.github/workflows/receive-contract-bump.yml@main
    with:
      prev-ref: ${{ github.event.client_payload.prevSha || inputs.prev-ref }}
      new-ref: ${{ github.event.client_payload.newSha || inputs.new-ref }}
      pr-url: ${{ github.event.client_payload.pullRequest || '' }}
```

- The event only arrives when your repository is in CheckID's [list of consumers](../../.github/cross-repo-consumers.yml) with `dispatch: true`. To be added, open a pull request there.
- `workflow_dispatch` lets you start it by hand and compare any two versions.
- Set `dry-run: true` to see the issue in the run summary without opening it.

## Check it in code too

The gate protects your repository. A tool that loads the registry when it runs can also test it there:

```python
major = int(registry.get("contractVersion", "1.0.0").split(".")[0])
if major != 1:
    raise SystemExit(f"This tool needs CheckID contract 1.x and found {registry['contractVersion']}.")
```
