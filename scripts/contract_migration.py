#!/usr/bin/env python3
"""Write the migration issue, and the check-by-check summary, for a breaking contract change.

Reads the JSON that check_contract_bump.py writes. Runs in the consumer's repository
through .github/workflows/receive-contract-bump.yml.

Usage:
    python scripts/contract_migration.py changes.json --pr-url URL --issue issue.md --comment comment.md
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = "https://github.com/Galvnyz/CheckID"
# GitHub refuses a comment over 65,536 characters.
MAX_COMMENT = 60_000

# The follow-up issue for each audit page in docs/audits/.
AUDIT_ISSUES = {
    "conditional-access": 372, "privileged-access": 373, "mfa-enforcement": 374, "authentication-methods": 375,
    "token-session-security": 376, "external-collaboration": 377, "defender-for-office": 378,
    "sharepoint-onedrive": 379, "teams": 380, "mail-flow": 381, "intune": 382,
    "defender-for-cloud-apps": 383, "power-platform": 384, "purview": 385,
}


def link(number: int) -> str:
    return f"[CheckID #{number}]({REPO_URL}/issues/{number})"


def audits_by_check(folder: Path) -> dict[str, list[int]]:
    """Which audit follow-up issues talk about a check."""
    found = defaultdict(list)
    for page, number in AUDIT_ISSUES.items():
        path = folder / f"{page}.md"
        if path.is_file():
            for check_id in set(re.findall(r"`([A-Z]+(?:-[A-Z0-9]+)+-\d{3})`", path.read_text(encoding="utf-8"))):
                found[check_id].append(number)
    return found


def next_step(change: dict) -> str:
    kind, subject, detail = change["kind"], change["subject"], change["detail"]
    if kind == "check removed":
        if detail:
            return f"Use `{detail}` in your collectors, maps and stored results."
        return "Stop evaluating this check. No other check replaces it."
    if kind == "framework mapping removed":
        return f"Drop the `{detail}` mapping for this check."
    if kind == "field no longer required":
        return f"Handle a missing `{subject.split('.')[-1]}`."
    if kind == "field removed from the schema":
        return f"Stop reading `{subject.split('.')[-1]}`."
    if kind == "allowed value removed":
        return f"Stop expecting the value `{detail}`."
    return ""


def related(change: dict, audits: dict[str, list[int]]) -> str:
    links = [link(number) for number in sorted(audits.get(change["subject"], []))]
    if change["kind"] == "check removed" and change["detail"]:
        links.insert(0, f"[Check ID namespaces]({REPO_URL}/blob/main/docs/CHECKID-NAMESPACES.md)")
    return ", ".join(links)


def breaking(report: dict) -> list[dict]:
    return [change for change in report["changes"] if change["level"] == "major"]


def issue_title(report: dict) -> str:
    return f"[CheckID] migrate to contract v{report['newContractVersion']}: breaking changes detected"


def issue_body(report: dict, pr_url: str, guide_url: str) -> str:
    major = breaking(report)
    counts = defaultdict(int)
    for change in major:
        counts[change["kind"]] += 1
    lines = [
        f"<!-- checkid-contract:{report['newContractVersion']} -->",
        f"CheckID moved its registry contract from **{report['prevContractVersion']}** to "
        f"**{report['newContractVersion']}**. Something that this repository may use was removed.",
        "",
        "### What changed",
        "",
        *[f"- {kind}: {count}" for kind, count in sorted(counts.items())],
        "",
        "The first comment lists every change and what to do about it.",
        "",
        "### To do",
        "",
        "- [ ] Search this repository for each check ID and framework key in the list",
        "- [ ] Make the changes in the \"Next step\" column",
        f"- [ ] Set `pinnedMajor` to {report['newContractVersion'].split('.')[0]} in `.github/checkid-contract.yml`",
        "- [ ] Take the CheckID release that has this contract, and run this repository's tests",
        "",
        "### Links",
        "",
    ]
    if pr_url:
        lines.append(f"- CheckID change: {pr_url}")
    lines.append(f"- Migration guide: {guide_url}")
    return "\n".join(lines) + "\n"


def migration_comment(report: dict, pr_url: str, audits: dict[str, list[int]]) -> str:
    marker = f"<!-- checkid-migration:{report['newContractVersion']} -->"
    head = [marker, f"### Every breaking change in contract v{report['newContractVersion']}", ""]
    if pr_url:
        head += [f"From {pr_url}", ""]
    head += ["| Where | What changed | Next step | Related |", "|---|---|---|---|"]
    rows = []
    for change in breaking(report):
        what = change["kind"] + (f": `{change['detail']}`" if change["detail"] and change["kind"] != "check removed" else "")
        rows.append(f"| `{change['subject']}` | {what} | {next_step(change)} | {related(change, audits)} |")
    text = "\n".join(head)
    for index, row in enumerate(rows):
        if len(text) + len(row) > MAX_COMMENT:
            text += (f"\n\n{len(rows) - index} more changes do not fit here. Run `scripts/check_contract_bump.py` "
                     "in CheckID on both versions to list them.")
            break
        text += "\n" + row
    return text + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("report", type=Path, help="JSON from check_contract_bump.py")
    parser.add_argument("--pr-url", default="", help="the CheckID pull request or commit that made the change")
    parser.add_argument("--guide-url", default=f"{REPO_URL}/blob/main/docs/CROSS-REPO-CONTRACTS.md")
    parser.add_argument("--audits", type=Path, default=ROOT / "docs" / "audits")
    parser.add_argument("--title", type=Path, help="write the issue title here")
    parser.add_argument("--issue", type=Path, required=True, help="write the issue text here")
    parser.add_argument("--comment", type=Path, required=True, help="write the summary comment here")
    args = parser.parse_args(argv)

    report = json.loads(args.report.read_text(encoding="utf-8"))
    if not breaking(report):
        print("No breaking changes, so there is nothing to migrate.")
        return 1
    if args.title:
        args.title.write_text(issue_title(report) + "\n", encoding="utf-8")
    args.issue.write_text(issue_body(report, args.pr_url, args.guide_url), encoding="utf-8")
    args.comment.write_text(migration_comment(report, args.pr_url, audits_by_check(args.audits)), encoding="utf-8")
    print(f"{len(breaking(report))} breaking changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
