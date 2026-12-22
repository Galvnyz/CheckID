#!/usr/bin/env python3
"""Check the reference data files and write their older layouts.

The files in REFERENCE_FILES share one shape: a list of entries with id,
displayName, classification, source and lastReviewed (docs/REFERENCE-DATA.md).
People edit `entries`. Two files also carry the layout they had before the
common shape, because consumers still read it. This script writes that older
layout from `entries`, so the two can't disagree.

Usage:
    python3 scripts/Build-ReferenceData.py           # write the older layouts
    python3 scripts/Build-ReferenceData.py --check   # fail if anything is wrong or stale
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SHARED_SCHEMA = "reference-data.schema.json"
REFERENCE_FILES = (
    "microsoft-first-party-appids.json",
    "power-platform-connectors.json",
    "role-tiers.json",
    "transport-rule-actions.json",
)


def _pick(entry: dict, names: tuple[str, ...]) -> dict:
    return {name: entry[name] for name in names if name in entry}


def add_role_tiers(data: dict) -> None:
    """tiers: {"0": {label, description, roles: {id: name}}}"""
    tiers = {}
    for key, info in data["classifications"].items():
        tiers[key.removeprefix("tier-")] = {
            **info,
            "roles": {e["id"]: e["displayName"] for e in data["entries"] if e["classification"] == key},
        }
    data["tiers"] = tiers


def add_app_ids(data: dict) -> None:
    """appIds: [{appId, name}] and ownerTenantIds: [{id, name}]"""
    data["lastUpdated"] = data["lastReviewed"]
    data["appIds"] = [
        {"appId": e["id"], "name": e["displayName"], **_pick(e, ("purpose", "ownerTenantHint"))}
        for e in data["entries"]
        if e["classification"] == "first-party-app"
    ]
    data["ownerTenantIds"] = [
        {"id": e["id"], "name": e["displayName"], **_pick(e, ("purpose", "knownExamples"))}
        for e in data["entries"]
        if e["classification"] == "owner-tenant"
    ]


OLDER_LAYOUTS = {
    "role-tiers.json": add_role_tiers,
    "microsoft-first-party-appids.json": add_app_ids,
}


def with_older_layout(name: str, data: dict) -> dict:
    result = copy.deepcopy(data)
    if name in OLDER_LAYOUTS:
        OLDER_LAYOUTS[name](result)
    return result


def find_problems(data: dict) -> list[str]:
    """Rules that JSON Schema can't express."""
    problems = []
    seen: set[str] = set()
    for entry in data["entries"]:
        key = entry["id"].lower()
        if key in seen:
            problems.append(f"{entry['id']}: listed twice")
        seen.add(key)
        if entry["classification"] not in data["classifications"]:
            problems.append(f"{entry['id']}: class '{entry['classification']}' is not in classifications")
        if entry["lastReviewed"] > data["lastReviewed"]:
            problems.append(f"{entry['id']}: lastReviewed is later than the file's lastReviewed")
        for rule in entry.get("raiseWhen", []):
            if rule["test"] == "matches":
                try:
                    re.compile(rule["value"])
                except re.error as error:
                    problems.append(f"{entry['id']}: '{rule['value']}' is not a regular expression ({error})")
    return problems


def schema_problems(name: str, data: dict) -> list[str]:
    import jsonschema  # only needed for --check

    problems = []
    for schema_name in (SHARED_SCHEMA, name.replace(".json", ".schema.json")):
        schema = json.loads((DATA_DIR / schema_name).read_text(encoding="utf-8"))
        for error in jsonschema.Draft202012Validator(schema).iter_errors(data):
            where = "/".join(str(part) for part in error.absolute_path)
            problems.append(f"{schema_name}: {error.message[:200]} at {where or 'top level'}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="report problems and write nothing")
    args = parser.parse_args()

    failed = False
    for name in REFERENCE_FILES:
        path = DATA_DIR / name
        current = path.read_text(encoding="utf-8")
        data = json.loads(current)
        built = with_older_layout(name, data)
        wanted = json.dumps(built, indent=2, ensure_ascii=False) + "\n"
        problems = find_problems(built)
        if args.check:
            problems += schema_problems(name, data)
            if current != wanted:
                problems.append("the older layout is out of date: run scripts/Build-ReferenceData.py")
        elif not problems and current != wanted:
            path.write_text(wanted, encoding="utf-8", newline="\n")
            print(f"{name}: written")
        for problem in problems:
            print(f"::error::{name}: {problem}")
        failed = failed or bool(problems)
        print(f"{name}: {len(data['entries'])} entries, {len(problems)} problems")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
