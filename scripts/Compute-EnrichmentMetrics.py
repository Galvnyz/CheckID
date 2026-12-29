#!/usr/bin/env python3
"""Measure how many checks have a rationale, an impact, references and a content source.

Usage:
    python scripts/Compute-EnrichmentMetrics.py <registry>                 # numbers for one registry
    python scripts/Compute-EnrichmentMetrics.py <main> <head>              # numbers for head, with the change since main
    python scripts/Compute-EnrichmentMetrics.py <main> <head> --gate       # fail when Critical/High content was lost

Options:
    --markdown PATH    also write the pull request comment
    --gate             exit 1 when the share of Critical/High checks with a rationale or an
                       impact falls by more than 0.5 percentage points (#281)
    --allow-drop       with --gate: warn, but do not fail (label ALLOW_ENRICHMENT_DROP)
    --missing PATH     write the Critical/High checks without a rationale or impact, by collector (#276)
    --weekly PATH      write the weekly report (#294); --previous PATH is last week's report, for the change

Without --gate the exit code is always 0. The comments carry a hidden marker, so CI can
update one comment and does not have to post a new one each time.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

STICKY_MARKER = "<!-- enrichment-metrics -->"
WEEKLY_MARKER = "<!-- enrichment-heartbeat -->"
ENRICHMENT_FIELDS = ("rationale", "impact", "references")
GATE_LIMIT_PP = 0.5
UNAUTHORED = "placeholder"

COHORTS = {
    "All checks": lambda check: True,
    "Critical and High": lambda check: check.get("impactRating", {}).get("severity") in ("Critical", "High"),
    "CIS M365 v6": lambda check: "cis-m365-v6" in check.get("frameworks", {}),
    "CIS M365 v7": lambda check: "cis-m365-v7" in check.get("frameworks", {}),
}
COHORT_FIELDS = {
    "rationale": lambda check: _populated(check, "rationale"),
    "impact": lambda check: _populated(check, "impact"),
    "2+ references": lambda check: len(check.get("references") or []) >= 2,
    "source stated": lambda check: bool(check.get("contentSource")),
    "reviewed by a person": lambda check: check.get("contentSource") in ("human-authored", "llm-drafted-reviewed"),
}


def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _populated(check: dict, field: str) -> bool:
    val = check.get(field)
    if field == "references":
        return bool(val)  # truthy list
    return bool((val or "").strip())


def overall(registry: dict) -> dict[str, int]:
    out = {"total": 0, "rationale": 0, "impact": 0, "references": 0}
    for c in registry.get("checks", []):
        out["total"] += 1
        for f in ENRICHMENT_FIELDS:
            if _populated(c, f):
                out[f] += 1
    return out


def per_framework(registry: dict) -> dict[str, dict[str, int]]:
    by_fw: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "rationale": 0, "impact": 0, "references": 0}
    )
    for c in registry.get("checks", []):
        flags = {f: _populated(c, f) for f in ENRICHMENT_FIELDS}
        for fw in c.get("frameworks", {}):
            row = by_fw[fw]
            row["total"] += 1
            for f in ENRICHMENT_FIELDS:
                if flags[f]:
                    row[f] += 1
    return dict(by_fw)


def cohorts(registry: dict) -> dict[str, dict[str, int]]:
    """{cohort: {total, <field>: count}} for the groups that have content targets."""
    out = {}
    for name, belongs in COHORTS.items():
        checks = [check for check in registry.get("checks", []) if belongs(check)]
        if checks:
            out[name] = {"total": len(checks),
                         **{field: sum(map(has, checks)) for field, has in COHORT_FIELDS.items()}}
    return out


def cohort_table(head: dict, before: dict | None) -> list[str]:
    lines = [f"| Group | Checks | {' | '.join(COHORT_FIELDS)} |", "|---|---:|" + "---:|" * len(COHORT_FIELDS)]
    for name, row in head.items():
        old = (before or {}).get(name)
        cells = [fmt_cell(row[field], row["total"], _delta_pp(row, old, field) if old else None) for field in COHORT_FIELDS]
        lines.append(f"| {name} | {row['total']} | {' | '.join(cells)} |")
    return lines


def missing(registry: dict) -> dict[str, list[str]]:
    """Critical/High checks without a rationale or impact, by collector. Placeholders are known gaps."""
    out: dict[str, list[str]] = defaultdict(list)
    for check in registry.get("checks", []):
        if COHORTS["Critical and High"](check) and check.get("contentSource") != UNAUTHORED:
            if not (_populated(check, "rationale") and _populated(check, "impact")):
                out[check.get("collector", "none")].append(check["checkId"])
    return dict(out)


def lost(main_reg: dict, head_reg: dict) -> list[str]:
    """Gate findings: what fell by more than the limit, and in which checks."""
    before, after = cohorts(main_reg).get("Critical and High"), cohorts(head_reg).get("Critical and High")
    if not before or not after:
        return []
    old = {check["checkId"]: check for check in main_reg["checks"]}
    findings = []
    for field in ("rationale", "impact"):
        drop = -_delta_pp(after, before, field)
        if drop > GATE_LIMIT_PP:
            ids = [check["checkId"] for check in head_reg["checks"] if COHORTS["Critical and High"](check)
                   and not _populated(check, field)
                   and (check["checkId"] not in old or _populated(old[check["checkId"]], field))]
            findings.append(f"Critical/High checks with {field}: {pct(before[field], before['total']):.1f}% -> "
                            f"{pct(after[field], after['total']):.1f}% ({drop:.1f} points lost). "
                            f"No {field}: {', '.join(ids[:20])}{' and more' if len(ids) > 20 else ''}")
    return findings


def render_weekly(head_reg: dict, previous: str) -> str:
    """The weekly report. Last week's numbers travel in a hidden comment in the report itself."""
    now = cohorts(head_reg)
    found = re.search(r"<!-- snapshot (\{.*?\}) -->", previous)
    before = json.loads(found[1]) if found else None
    lines = [WEEKLY_MARKER, f"Numbers for `data/registry.json` {head_reg.get('schemaVersion', '')} "
             f"({head_reg.get('dataVersion', '')}). "
             + ("Changes are since the last report." if before else "This is the first report."), "", *cohort_table(now, before)]
    fallen = [f"{name}: {field}" for name, row in now.items() for field in COHORT_FIELDS
              if before and name in before and _delta_pp(row, before[name], field) <= -0.05]
    if fallen:
        lines += ["", "⚠️ Lower than last time: " + ", ".join(fallen)]
    gaps = missing(head_reg)
    if gaps:
        lines += ["", "Critical and High checks without a rationale or impact: "
                  + ", ".join(f"{collector} {len(ids)}" for collector, ids in sorted(gaps.items()))]
    lines += ["", f"<!-- snapshot {json.dumps(now)} -->"]
    return "\n".join(lines) + "\n"


def pct(numer: int, denom: int) -> float:
    return (numer / denom * 100.0) if denom else 0.0


def fmt_cell(numer: int, denom: int, delta_pp: float | None) -> str:
    """Render one table cell: 'X.X% (n/d)' plus optional ' (Δ+P.Pp)'."""
    p = pct(numer, denom)
    s = f"{p:.1f}% ({numer}/{denom})"
    if delta_pp is not None and abs(delta_pp) >= 0.05:
        sign = "+" if delta_pp > 0 else ""
        s += f" ({sign}{delta_pp:.1f}pp)"
    return s


def render_console(
    head_overall: dict,
    head_per_fw: dict,
    main_overall: dict | None = None,
    main_per_fw: dict | None = None,
) -> str:
    lines = []
    lines.append("Enrichment metrics (rationale / impact / references)")
    lines.append("")

    def row(label: str, numer_key_pairs: list[tuple[int, int]]) -> str:
        cells = []
        for n, d in numer_key_pairs:
            cells.append(f"{pct(n, d):>5.1f}% ({n}/{d})")
        return f"  {label:<24} " + "  ".join(cells)

    lines.append(f"{'':26}  rationale         impact            references")
    lines.append(row("(overall)", [
        (head_overall["rationale"], head_overall["total"]),
        (head_overall["impact"], head_overall["total"]),
        (head_overall["references"], head_overall["total"]),
    ]))

    for fw in sorted(head_per_fw):
        r = head_per_fw[fw]
        lines.append(row(fw, [
            (r["rationale"], r["total"]),
            (r["impact"], r["total"]),
            (r["references"], r["total"]),
        ]))

    if main_overall is not None:
        lines.append("")
        lines.append("(comparison vs main: see --markdown output for delta detail)")
    return "\n".join(lines)


def _delta_pp(head: dict, main: dict, field: str) -> float:
    return pct(head[field], head["total"]) - pct(main.get(field, 0), main.get("total", 0))


def render_markdown(
    head_overall: dict,
    head_per_fw: dict,
    main_overall: dict | None = None,
    main_per_fw: dict | None = None,
    head_cohorts: dict | None = None,
    main_cohorts: dict | None = None,
) -> str:
    has_main = main_overall is not None
    lines: list[str] = [STICKY_MARKER, "", "## Content enrichment population", ""]

    # Headline row
    if has_main:
        d_r = _delta_pp(head_overall, main_overall, "rationale")
        d_i = _delta_pp(head_overall, main_overall, "impact")
        d_f = _delta_pp(head_overall, main_overall, "references")
        lines.append(
            f"**Overall ({head_overall['total']} checks):** "
            f"rationale {fmt_cell(head_overall['rationale'], head_overall['total'], d_r)} • "
            f"impact {fmt_cell(head_overall['impact'], head_overall['total'], d_i)} • "
            f"references {fmt_cell(head_overall['references'], head_overall['total'], d_f)}"
        )
    else:
        lines.append(
            f"**Overall ({head_overall['total']} checks):** "
            f"rationale {fmt_cell(head_overall['rationale'], head_overall['total'], None)} • "
            f"impact {fmt_cell(head_overall['impact'], head_overall['total'], None)} • "
            f"references {fmt_cell(head_overall['references'], head_overall['total'], None)}"
        )
    lines.append("")

    if head_cohorts:
        lines += [*cohort_table(head_cohorts, main_cohorts), ""]

    lines.append("| Framework | n | rationale | impact | references |")
    lines.append("|---|---:|---:|---:|---:|")
    for fw in sorted(head_per_fw):
        head_row = head_per_fw[fw]
        main_row = (main_per_fw or {}).get(fw)
        d_r = _delta_pp(head_row, main_row, "rationale") if main_row else None
        d_i = _delta_pp(head_row, main_row, "impact") if main_row else None
        d_f = _delta_pp(head_row, main_row, "references") if main_row else None
        lines.append(
            f"| `{fw}` | {head_row['total']} | "
            f"{fmt_cell(head_row['rationale'], head_row['total'], d_r)} | "
            f"{fmt_cell(head_row['impact'], head_row['total'], d_i)} | "
            f"{fmt_cell(head_row['references'], head_row['total'], d_f)} |"
        )
    lines.append("")
    lines.append(f"_The build fails when the share of Critical/High checks with a rationale or impact falls by more "
                 f"than {GATE_LIMIT_PP} points, unless the pull request has the label `ALLOW_ENRICHMENT_DROP`._")
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="+", type=Path, help="<head> for snapshot, or <main> <head> for comparison")
    p.add_argument("--markdown", type=Path, default=None)
    p.add_argument("--gate", action="store_true")
    p.add_argument("--allow-drop", action="store_true")
    p.add_argument("--missing", type=Path)
    p.add_argument("--weekly", type=Path)
    p.add_argument("--previous", type=Path)
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    if len(args.paths) == 1:
        head = load(args.paths[0])
        main_reg = None
    elif len(args.paths) == 2:
        main_reg = load(args.paths[0])
        head = load(args.paths[1])
    else:
        print("::error::expected 1 (snapshot) or 2 (comparison) registry paths", file=sys.stderr)
        # Still exit 0 — script is non-blocking by contract.
        return 0

    head_overall = overall(head)
    head_per_fw = per_framework(head)
    main_overall = overall(main_reg) if main_reg is not None else None
    main_per_fw = per_framework(main_reg) if main_reg is not None else None

    print(render_console(head_overall, head_per_fw, main_overall, main_per_fw))

    if args.markdown is not None:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(
            render_markdown(head_overall, head_per_fw, main_overall, main_per_fw,
                            cohorts(head), cohorts(main_reg) if main_reg is not None else None),
            encoding="utf-8",
        )
        print(f"\nMarkdown written to {args.markdown}", file=sys.stderr)

    if args.missing is not None:
        gaps = missing(head)
        args.missing.write_text(json.dumps({"total": sum(map(len, gaps.values())), "byCollector": gaps}, indent=2) + "\n",
                                encoding="utf-8")
    if args.weekly is not None:
        previous = args.previous.read_text(encoding="utf-8") if args.previous and args.previous.exists() else ""
        args.weekly.write_text(render_weekly(head, previous), encoding="utf-8")

    if args.gate and main_reg is not None:
        findings = lost(main_reg, head)
        for finding in findings:
            print(f"::{'warning' if args.allow_drop else 'error'}::{finding}")
        return 1 if findings and not args.allow_drop else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
