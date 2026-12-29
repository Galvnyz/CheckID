#!/usr/bin/env python3
"""Fill the numbers, tables and the example check in the docs from the registry.

A doc marks the place with a pair of comments, and this script writes what is between them:

    <!-- facts:collectors -->
    ...
    <!-- /facts -->

Usage:
    python scripts/Build-DocFacts.py            # update the docs
    python scripts/Build-DocFacts.py --check    # exit 1 when a doc is out of date (CI)
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["README.md", "SCHEMA.md", "VERSIONING.md", "REFERENCES.md", "docs/CheckId-Guide.md", "docs/architecture.md",
        "docs/data-quality-guarantees.md", "docs/CROSS-REPO-CONTRACTS.md"]
BLOCK = re.compile(r"(<!-- facts:([a-z-]+) -->\n)(.*?)(<!-- /facts -->)", re.S)
EXAMPLE = "TEAMS-MEETING-001"
URL = "https://github.com/Galvnyz/CheckID/blob/main/"


def read(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def table(header: list[str], rows: list[list]) -> str:
    align = ["---:" if all(isinstance(row[n], int) for row in rows) else "---" for n in range(len(header))]
    cell = lambda value: f"{value:,}" if isinstance(value, int) else str(value)
    return "\n".join([f"| {' | '.join(header)} |", f"|{'|'.join(align)}|",
                      *(f"| {' | '.join(map(cell, row))} |" for row in rows)])


class Facts:
    def __init__(self):
        self.registry = read("data/registry.json")
        self.checks = self.registry["checks"]
        self.map = read("data/scf-framework-map.json")
        self.frameworks = sorted((read(path.relative_to(ROOT).as_posix()) for path in (ROOT / "data/frameworks").glob("*.json")),
                                 key=lambda framework: framework["displayOrder"])
        self.mapped = Counter(key for check in self.checks for key in check["frameworks"])
        self.azure = [check for check in self.checks if check["collector"] == "AzAssess"]

    def badges(self):
        checks, frameworks = len(self.checks), len(self.mapped)
        return (f"[![Checks](https://img.shields.io/badge/checks-{checks}-blue)]({URL}data/registry.json)\n"
                f"[![Frameworks](https://img.shields.io/badge/frameworks-{frameworks}-blue)]({URL}SCHEMA.md#supported-frameworks)")

    def coverage(self):
        windows = sum(check["checkId"].startswith("WIN-") for check in self.azure)
        manual = sum(not check["hasAutomatedCheck"] for check in self.checks)
        catalogs = sum("baselineCatalog" in framework for framework in self.frameworks)
        return "\n".join([
            f"- {len(self.checks):,} checks: {len(self.checks) - len(self.azure)} for Microsoft 365, "
            f"{len(self.azure) - windows} for Azure and {windows} for Windows Server",
            f"- {len(self.checks) - manual:,} can be checked by a tool, {manual} need a person",
            f"- {len(self.mapped)} compliance frameworks mapped, plus {catalogs} CIS benchmarks as rule catalogs",
            f"- {sum('deprecatedFor' in check for check in self.checks)} older checks are deprecated and name the check that replaces them"])

    def version(self):
        return (f"Registry schema **{self.registry['schemaVersion']}**, contract **{self.registry['contractVersion']}**, "
                f"built from SCF {self.map['scfDatabaseVersion']}.")

    def pin(self):
        major = self.registry["schemaVersion"].split(".")[0]
        return ("```powershell\n"
                f"RequiredModules = @(@{{ ModuleName = 'CheckID'; ModuleVersion = '{self.registry['schemaVersion']}'; "
                f"MaximumVersion = '{major}.999.999' }})\n```")

    def frameworks_table(self):
        rows = []
        for framework in self.frameworks:
            key = framework["frameworkId"]
            if "baselineCatalog" in framework:
                rows.append([framework["label"], f"`{key}`", f"{framework['totalControls']} rules",
                             f"[Rule catalog]({'' if self.nested else 'docs/'}BASELINE-CATALOGS.md)"])
                continue
            scf = self.map["frameworks"].get(key) or (self.map["frameworks"]["iso-27001"] if key == "iso-27002" else None)
            ids = scf and scf["scfFrameworkId"]
            rows.append([framework["label"], f"`{key}`", f"{self.mapped[key]:,} checks",
                         f"SCF (framework {', '.join(map(str, ids)) if isinstance(ids, list) else ids})" if scf else "CheckID"])
        return table(["Framework", "Key", "Coverage", "Mapped by"], rows)

    def collectors(self):
        rows = []
        for collector, count in Counter(check["collector"] for check in self.checks).most_common():
            prefixes = Counter(check["checkId"].split("-")[0] for check in self.checks if check["collector"] == collector)
            rows.append([f"`{collector}`", count, ", ".join(f"`{prefix}`" for prefix, _ in prefixes.most_common())])
        return table(["Collector", "Checks", "ID prefixes"], rows)

    def content(self):
        def share(checks, has):
            return f"{sum(map(has, checks)) / len(checks) * 100:.0f}%"
        groups = {"All checks": self.checks,
                  "Critical and High severity": [c for c in self.checks if c["impactRating"]["severity"] in ("Critical", "High")],
                  "Microsoft 365": [c for c in self.checks if c["collector"] != "AzAssess"],
                  "Azure and Windows Server": self.azure}
        return table(["Group", "Checks", "Rationale and impact", "Two or more references", "Reviewed by a person"], [
            [name, len(checks), share(checks, lambda c: bool(c.get("rationale") and c.get("impact"))),
             share(checks, lambda c: len(c.get("references", [])) >= 2),
             share(checks, lambda c: c.get("contentSource") in ("human-authored", "llm-drafted-reviewed"))]
            for name, checks in groups.items()])

    def domains(self):
        """Mermaid pie of the largest SCF domains, by the letters of the control ID."""
        counts = Counter(check["scf"]["primaryControlId"].split("-")[0] for check in self.checks)
        names = {check["scf"]["primaryControlId"].split("-")[0]: check["scf"]["domain"] for check in self.checks}
        top = counts.most_common(8)
        rest = len(self.checks) - sum(count for _, count in top)
        return "\n".join(["```mermaid", "pie title Checks by SCF domain",
                          *(f'    "{names[key].replace("&", "and")} ({key})" : {count}' for key, count in top),
                          f'    "Other ({len(counts) - len(top)} domains)" : {rest}', "```"])

    def example(self):
        """One real check. Long lists keep one entry and long texts are cut, so that it stays readable."""
        def cut(value):
            if isinstance(value, dict):
                return {key: cut(item) for key, item in value.items()}
            if isinstance(value, list) and value and isinstance(value[0], (dict, str)):
                return [cut(value[0]), *(["..."] if len(value) > 1 else [])]
            return value[:117] + "..." if isinstance(value, str) and len(value) > 120 else value
        check = next(check for check in self.checks if check["checkId"] == EXAMPLE)
        keep = ("nist-800-53", "nist-csf", "cis-m365-v7")
        shown = {**check, "frameworks": {key: value for key, value in check["frameworks"].items() if key in keep}}
        return "```json\n" + json.dumps(cut(shown), indent=2, ensure_ascii=False) + "\n```"

    def render(self, name: str, doc: str) -> str:
        self.nested = "/" in doc
        return {"badges": self.badges, "coverage": self.coverage, "version": self.version, "pin": self.pin,
                "frameworks": self.frameworks_table, "collectors": self.collectors, "content": self.content,
                "domains": self.domains, "example": self.example}[name]()


def update(text: str, doc: str, facts: Facts) -> str:
    return BLOCK.sub(lambda found: f"{found[1]}{facts.render(found[2], doc)}\n{found[4]}", text)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="change nothing, exit 1 when a doc is out of date")
    args = parser.parse_args(argv)
    facts, stale = Facts(), []
    for doc in DOCS:
        path = ROOT / doc
        text = path.read_text(encoding="utf-8")
        new = update(text, doc, facts)
        if new != text:
            stale.append(doc)
            if not args.check:
                path.write_text(new, encoding="utf-8", newline="\n")
    if args.check and stale:
        print(f"::error::Out of date: {', '.join(stale)}. Run `python scripts/Build-DocFacts.py` and commit the result.")
        return 1
    print(f"{len(DOCS)} docs are up to date" if not stale else f"Updated {', '.join(stale)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
