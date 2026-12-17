#!/usr/bin/env python3
"""Fail when CIS Benchmark prose appears in public check descriptions.

CheckID never redistributes CIS-authored Description, Rationale, Impact,
Audit or Remediation text (LICENSES/CIS-CONSUMER-SIDE.md). Descriptions of
CIS-sourced checks are written from the recommendation title instead
(scripts/cis_derived_description.py). This guard catches the phrases and
shapes that copied benchmark prose carries, so it cannot creep back in through
a source file, a candidate promotion or a hand edit.

Usage:
    python scripts/Validate-NoCisProse.py [paths...]

Defaults to data/registry.json, data/az-assess-source-checks.json and
candidates/az-candidates.json.

Exit codes:
    0 - clean
    1 - at least one field looks like copied CIS prose
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATHS = [
    REPO_ROOT / "data" / "registry.json",
    REPO_ROOT / "data" / "az-assess-source-checks.json",
    REPO_ROOT / "candidates" / "az-candidates.json",
]

# Phrases characteristic of CIS Benchmark prose sections.
MARKERS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"recommended state for this setting",
        r"\*\*note( #?\d+)?:?\*\*",
        r"\bthis policy setting (determines|allows|controls|specifies|prevents)",
        r"\brationale statement\b",
        r"\bimpact statement\b",
        r"\baudit procedure\b",
        r"\bremediation procedure\b",
        r"please read the section overview",
    )
]

# CIS-sourced (AzAssess) descriptions are title-derived and short. Anything
# much longer was almost certainly pasted from a benchmark.
MAX_AZASSESS_DESCRIPTION = 300


def _checks(data):
    if isinstance(data, dict):
        return data.get("checks", [])
    return data if isinstance(data, list) else []


def problems_in(check: dict) -> list[str]:
    found = []
    scf = check.get("scf") or {}
    impact = check.get("impactRating") or {}
    remediation = check.get("remediation")
    fields = {
        "scf.controlDescription": scf.get("controlDescription"),
        "impactRating.rationale": impact.get("rationale"),
        "remediation.notes": remediation.get("notes") if isinstance(remediation, dict) else None,
    }
    for name, value in fields.items():
        if not isinstance(value, str):
            continue
        for marker in MARKERS:
            if marker.search(value):
                found.append(f"{name}: matches '{marker.pattern}'")
    desc = fields["scf.controlDescription"]
    if (
        check.get("collector") == "AzAssess"
        and isinstance(desc, str)
        and len(desc) > MAX_AZASSESS_DESCRIPTION
    ):
        found.append(
            f"scf.controlDescription: {len(desc)} chars > {MAX_AZASSESS_DESCRIPTION} "
            "(write it from the title, see scripts/cis_derived_description.py)"
        )
    return found


def main(argv: list[str]) -> int:
    paths = [Path(p) for p in argv] or DEFAULT_PATHS
    failures = 0
    for path in paths:
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for check in _checks(data):
            for problem in problems_in(check):
                failures += 1
                print(f"{path.name}: {check.get('checkId', '?')}: {problem}")
    if failures:
        print(
            f"\n{failures} field(s) look like copied CIS Benchmark prose. "
            "See LICENSES/CIS-CONSUMER-SIDE.md."
        )
        return 1
    print("No CIS Benchmark prose found in public check descriptions.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
