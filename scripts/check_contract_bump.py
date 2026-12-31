#!/usr/bin/env python3
"""Compare two versions of registry.json and say how far contractVersion must move.

The rules are in docs/CROSS-REPO-CONTRACTS.md. In short:

    major   something a consumer relies on is gone: a check, a framework mapping,
            a required field, a schema field or an allowed value
    minor   something was added
    patch   a value or a text changed

Usage:
    git show origin/main:data/registry.json > /tmp/base.json
    python scripts/check_contract_bump.py /tmp/base.json data/registry.json
    python scripts/check_contract_bump.py /tmp/base.json data/registry.json --write   # set the version it needs

Exit codes: 0 = contractVersion moved far enough, 1 = it did not.
"""
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

LEVELS = ("none", "patch", "minor", "major")
# Registries from before the field existed (v3.0.0 to v3.9.0) count as this version.
BASELINE = "1.0.0"
MAX_ROWS = 50


@dataclass(frozen=True)
class Change:
    level: str
    kind: str
    subject: str
    detail: str = ""


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def contract_version(registry: dict) -> str:
    return registry.get("contractVersion", BASELINE)


def parse(version: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        raise ValueError(f"contractVersion '{version}' is not MAJOR.MINOR.PATCH")
    return tuple(int(part) for part in match.groups())


def bump(version: str, level: str) -> str:
    major, minor, patch = parse(version)
    return {
        "none": version,
        "patch": f"{major}.{minor}.{patch + 1}",
        "minor": f"{major}.{minor + 1}.0",
        "major": f"{major + 1}.0.0",
    }[level]


def compare_checks(base: dict, head: dict) -> list[Change]:
    before = {check["checkId"]: check for check in base["checks"]}
    after = {check["checkId"]: check for check in head["checks"]}
    changes = []
    for check_id in sorted(before.keys() - after.keys()):
        changes.append(Change("major", "check removed", check_id, before[check_id].get("deprecatedFor", "")))
    for check_id in sorted(after.keys() - before.keys()):
        changes.append(Change("minor", "check added", check_id))
    for check_id in sorted(before.keys() & after.keys()):
        old, new = before[check_id], after[check_id]
        if old == new:
            continue
        found = []
        old_frameworks, new_frameworks = old.get("frameworks", {}), new.get("frameworks", {})
        for key in sorted(old_frameworks.keys() - new_frameworks.keys()):
            found.append(Change("major", "framework mapping removed", check_id, key))
        for key in sorted(new_frameworks.keys() - old_frameworks.keys()):
            found.append(Change("minor", "framework mapping added", check_id, key))
        for key in sorted(new.keys() - old.keys()):
            found.append(Change("minor", "field added", check_id, key))
        # Fields that a consumer must already treat as optional can go without a major bump.
        # Losing a required one also shows up as a schema change.
        changed = [key for key in sorted(old) if key != "frameworks" and old[key] != new.get(key)]
        changed += [f"frameworks.{key}" for key in sorted(old_frameworks.keys() & new_frameworks.keys())
                    if old_frameworks[key] != new_frameworks[key]]
        if changed:
            found.append(Change("patch", "content changed", check_id, ", ".join(changed)))
        changes += found
    return changes


def compare_schemas(base, head, path: str = "") -> list[Change]:
    """Fields and allowed values that a schema gained or lost, at any depth."""
    changes = []
    if isinstance(base, dict) and isinstance(head, dict):
        where = path or "registry"
        for field in sorted(set(base.get("required", [])) - set(head.get("required", []))):
            changes.append(Change("major", "field no longer required", f"{where}.{field}"))
        old_values, new_values = base.get("enum"), head.get("enum")
        if isinstance(old_values, list) and isinstance(new_values, list):
            for value in [v for v in old_values if v not in new_values]:
                changes.append(Change("major", "allowed value removed", where, str(value)))
            for value in [v for v in new_values if v not in old_values]:
                changes.append(Change("minor", "allowed value added", where, str(value)))
        old_fields, new_fields = base.get("properties", {}), head.get("properties", {})
        for field in sorted(old_fields.keys() - new_fields.keys()):
            changes.append(Change("major", "field removed from the schema", f"{where}.{field}"))
        for field in sorted(new_fields.keys() - old_fields.keys()):
            changes.append(Change("minor", "field added to the schema", f"{where}.{field}"))
        for field in sorted(old_fields.keys() & new_fields.keys()):
            changes += compare_schemas(old_fields[field], new_fields[field], f"{where}.{field}")
        for name in sorted(base.get("$defs", {}).keys() & head.get("$defs", {}).keys()):
            changes += compare_schemas(base["$defs"][name], head["$defs"][name], name)
        if isinstance(base.get("items"), dict) and isinstance(head.get("items"), dict):
            changes += compare_schemas(base["items"], head["items"], where)
    return changes


def required_level(changes: list[Change]) -> str:
    return max((change.level for change in changes), key=LEVELS.index, default="none")


def actual_level(before: str, after: str) -> str:
    """How far the version moved. A step backwards counts as none."""
    old, new = parse(before), parse(after)
    if new <= old:
        return "none"
    return "major" if new[0] > old[0] else "minor" if new[1] > old[1] else "patch"


def evaluate(before: str, after: str, changes: list[Change]) -> tuple[bool, str]:
    needed = required_level(changes)
    if parse(after) < parse(before):
        return False, f"contractVersion went back from {before} to {after}. It can only go up."
    if LEVELS.index(actual_level(before, after)) < LEVELS.index(needed):
        return False, (f"This change needs a {needed} bump. Set contractVersion to {bump(before, needed)}: run "
                       "`python scripts/check_contract_bump.py <base registry.json> data/registry.json --write`.")
    if needed == "none":
        return True, f"No change to the contract. contractVersion is {after}."
    return True, f"contractVersion {before} to {after} covers this {needed} change."


def markdown(before: str, after: str, changes: list[Change], message: str, ok: bool) -> str:
    lines = ["<!-- contract-bump -->", "### Registry contract", "", f"{'✅' if ok else '❌'} {message}", ""]
    shown = sorted(changes, key=lambda change: -LEVELS.index(change.level))
    if shown:
        lines += ["| Bump | Change | Where | Detail |", "|---|---|---|---|"]
        lines += [f"| {c.level} | {c.kind} | `{c.subject}` | {c.detail} |" for c in shown[:MAX_ROWS]]
        if len(shown) > MAX_ROWS:
            lines += ["", f"{len(shown) - MAX_ROWS} more changes are not shown."]
        lines += ["", "[What each bump means](https://github.com/Galvnyz/CheckID/blob/main/docs/CROSS-REPO-CONTRACTS.md)"]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("base", type=Path, help="registry.json before the change")
    parser.add_argument("head", type=Path, help="registry.json after the change")
    parser.add_argument("--base-schema", type=Path, help="registry.schema.json before the change")
    parser.add_argument("--head-schema", type=Path, help="registry.schema.json after the change")
    parser.add_argument("--markdown", type=Path, help="write a report for a pull request comment")
    parser.add_argument("--json", type=Path, help="write the changes as JSON")
    parser.add_argument("--write", action="store_true", help="set contractVersion in the head file when it is too low")
    args = parser.parse_args(argv)

    base, head = load(args.base), load(args.head)
    changes = compare_checks(base, head)
    if args.base_schema and args.head_schema:
        changes += compare_schemas(load(args.base_schema), load(args.head_schema))
    before, after = contract_version(base), contract_version(head)
    ok, message = evaluate(before, after, changes)

    if not ok and args.write:
        target = bump(before, required_level(changes))
        text = args.head.read_text(encoding="utf-8")
        text, count = re.subn(r'"contractVersion": "[^"]*"', f'"contractVersion": "{target}"', text, count=1)
        if not count:
            raise SystemExit(f"{args.head} has no contractVersion field. Rebuild it with scripts/Build-Registry.py.")
        args.head.write_text(text, encoding="utf-8", newline="\n")
        after = target
        ok, message = evaluate(before, after, changes)

    if args.markdown:
        args.markdown.write_text(markdown(before, after, changes, message, ok), encoding="utf-8")
    if args.json:
        args.json.write_text(json.dumps({
            "prevContractVersion": before, "newContractVersion": after,
            "requiredBump": required_level(changes), "changes": [asdict(change) for change in changes],
        }, indent=2) + "\n", encoding="utf-8")

    counts = {level: sum(change.level == level for change in changes) for level in reversed(LEVELS[1:])}
    print(", ".join(f"{count} {level}" for level, count in counts.items()))
    print(message if ok else f"::error::{message}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
