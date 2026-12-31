#!/usr/bin/env python3
"""Decide which repositories to tell about a contract change, and what to tell them.

Prints two lines for $GITHUB_OUTPUT: consumers (repository names, empty unless the major
part of contractVersion went up) and payload (the repository_dispatch client payload).
"""
import json
import os
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_contract_bump as contract  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GUIDE = "https://github.com/Galvnyz/CheckID/blob/main/docs/CROSS-REPO-CONTRACTS.md"
# GitHub limits a payload to 64 KB. The receiver compares both commits itself, so this list is only a preview.
PREVIEW = 20


def plan(base: dict, head: dict, consumers: list[dict], env: dict) -> tuple[list[str], dict]:
    before, after = contract.contract_version(base), contract.contract_version(head)
    major = contract.parse(after)[0] > contract.parse(before)[0]
    names = [entry["repo"].split("/")[1] for entry in consumers if entry.get("dispatch")] if major else []
    changes = [c for c in contract.compare_checks(base, head) if c.level == "major"]
    payload = {
        "prevContractVersion": before,
        "newContractVersion": after,
        "prevSha": env.get("BEFORE", ""),
        "newSha": env.get("GITHUB_SHA", ""),
        "pullRequest": env.get("PR_URL", ""),
        "migrationGuide": GUIDE,
        "breakingChanges": [f"{c.kind}: {c.subject}" + (f" ({c.detail})" if c.detail else "") for c in changes[:PREVIEW]],
        "breakingChangeCount": len(changes),
    }
    return names, payload


def main() -> int:
    base, head = (contract.load(Path(name)) for name in sys.argv[1:3])
    listed = yaml.safe_load((ROOT / ".github" / "cross-repo-consumers.yml").read_text(encoding="utf-8"))
    names, payload = plan(base, head, listed["consumers"], dict(os.environ))
    print(f"consumers={json.dumps(names)}")
    print(f"payload={json.dumps(payload)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
