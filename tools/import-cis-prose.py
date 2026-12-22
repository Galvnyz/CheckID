#!/usr/bin/env python3
"""Consumer-side importer for CIS-authored benchmark prose (#347 phase 2, #421).

Reads YOUR LICENSED COPY of a CIS Benchmark spreadsheet and writes
data/<framework-key>-authored.local.json, a gitignored artifact that stays on
your machine. Any CIS benchmark export with the usual "Combined Profiles" sheet
works; the framework key comes from the file name.

The CIS SecureSuite membership agreement permits members to use CIS Benchmark
content for internal use within the member organization. It does NOT permit
public redistribution. CheckID respects this by never carrying CIS-authored
prose in the public repository; instead, the structure (the cisAuthored block
in the schema) accepts the data when each consumer populates it locally.

Output file shape:

    {
      "schemaVersion": "1.1.0",
      "framework": "cis-m365-v7",
      "source": "CIS_Microsoft_365_Foundations_Benchmark_v7.0.0.xlsx",
      "license": "CC BY-NC-SA 4.0 + CIS SecureSuite member agreement (internal use only)",
      "_warning": "Do NOT commit. Do NOT redistribute publicly. See LICENSES/CIS-CONSUMER-SIDE.md.",
      "controls": {
        "1.1.1": {
          "description": "<verbatim>",
          "rationale": "<verbatim>",
          "impact": "<verbatim>",
          "remediation": "<verbatim>",
          "audit": "<verbatim>",
          "additionalInfo": "<verbatim>"
        },
        ...
      }
    }

scripts/Build-Registry.py merges each artifact it finds into the
frameworks.<framework-key>.cisAuthored block of the checks mapped to that
framework, and no-ops when none is present (the public CheckID flow).

Usage:
    python tools/import-cis-prose.py                            # every benchmark found in --cis-dir
    python tools/import-cis-prose.py --cis-dir path/to/SecFrame/CIS
    python tools/import-cis-prose.py --benchmark cis-m365-v7    # one benchmark
    python tools/import-cis-prose.py --file path/to/CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx
    python tools/import-cis-prose.py --include description,rationale  # subset of fields
    python tools/import-cis-prose.py --list                     # show what --cis-dir holds

Exit codes:
    0  success
    1  XLSX file not found
    2  XLSX missing expected columns, or unusable arguments
"""
import argparse
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

try:
    import openpyxl
except ImportError:
    raise SystemExit("ERROR: openpyxl is required. Run: pip install openpyxl")


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CIS_DIR = REPO_ROOT.parent / "SecFrame" / "CIS"
OUTPUT_DIR = REPO_ROOT / "data"
OUTPUT_SUFFIX = "-authored.local.json"

SCHEMA_VERSION = "1.1.0"
SHEET_NAME = "Combined Profiles"

# Benchmark name as it appears in the CIS file name -> framework key stem.
# The major version is appended, so "Microsoft_365_Foundations" v7.0.0 becomes
# cis-m365-v7. A benchmark that is not listed gets a key built from its name.
BENCHMARK_STEMS = {
    "Microsoft_365_Foundations": "cis-m365",
    "Microsoft_Dynamics_365_Power_Platform": "cis-power-platform",
    "Microsoft_Intune_for_Windows_11": "cis-intune-win11",
    "Microsoft_Intune_for_Microsoft_Defender_Antivirus": "cis-intune-defender-av",
    "Microsoft_Edge": "cis-edge",
    "Microsoft_Office_Enterprise": "cis-office-enterprise",
    "Microsoft_Windows_Server_2025": "cis-windows-server-2025",
}

# CIS_<name>[_Benchmark]_v<major>.<minor>.<patch>.xlsx. The "-Certification" and
# "_Certification" variants hold an audit worksheet rather than the benchmark.
FILE_NAME = re.compile(r"^CIS_(?P<name>.+?)(?:_Benchmark)?_v(?P<version>\d+(?:\.\d+)+)\.xlsx$", re.IGNORECASE)

# Map CIS spreadsheet column names to cisAuthored field names (matches
# data/registry.schema.json $defs.cisAuthoredProse).
COLUMN_MAP = OrderedDict([
    ("Description",           "description"),
    ("Rationale Statement",   "rationale"),
    ("Impact Statement",      "impact"),
    ("Remediation Procedure", "remediation"),
    ("Audit Procedure",       "audit"),
    ("Additional Information", "additionalInfo"),
])


def detect_benchmark(file_name: str) -> tuple[str, tuple[int, ...]] | None:
    """(framework key, version) for a CIS benchmark file name, or None."""
    match = FILE_NAME.match(file_name)
    if not match:
        return None
    version = tuple(int(part) for part in match.group("version").split("."))
    name = match.group("name")
    stem = BENCHMARK_STEMS.get(name)
    if stem is None:
        slug = re.sub(r"[^a-z0-9]+", "-", re.sub(r"^Microsoft_", "", name).lower()).strip("-")
        stem = f"cis-{slug}"
    return f"{stem}-v{version[0]}", version


def find_benchmarks(cis_dir: Path) -> dict[str, Path]:
    """{framework key: newest matching XLSX} for a directory of CIS exports."""
    newest: dict[str, tuple[tuple[int, ...], Path]] = {}
    for path in sorted(cis_dir.glob("*.xlsx")):
        detected = detect_benchmark(path.name)
        if detected is None:
            continue
        key, version = detected
        if key not in newest or version > newest[key][0]:
            newest[key] = (version, path)
    return {key: path for key, (_, path) in sorted(newest.items())}


def output_path(framework_key: str) -> Path:
    return OUTPUT_DIR / f"{framework_key}{OUTPUT_SUFFIX}"


def _opt_col(headers: tuple, name: str) -> int | None:
    for i, h in enumerate(headers):
        if h == name:
            return i
    return None


def _cell_text(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def import_prose(xlsx_path: Path, include_fields: set[str] | None) -> dict:
    """Extract per-recommendation CIS-authored prose from the XLSX.

    Returns {rec_id: {field: prose_text, ...}, ...}, omitting empty fields.
    """
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    if SHEET_NAME not in wb.sheetnames:
        print(f"ERROR: {xlsx_path.name} has no '{SHEET_NAME}' sheet")
        sys.exit(2)
    rows = list(wb[SHEET_NAME].iter_rows(values_only=True))
    headers = rows[0] if rows else ()

    rec_col = _opt_col(headers, "Recommendation #")
    if rec_col is None:
        print(f"ERROR: 'Recommendation #' column not found in '{SHEET_NAME}' sheet of {xlsx_path.name}")
        sys.exit(2)

    # Resolve each requested column; skip silently if a column is missing
    # from this XLSX version (the spreadsheet shape evolves between releases).
    field_cols: list[tuple[int, str]] = []
    missing: list[str] = []
    for xlsx_name, json_field in COLUMN_MAP.items():
        if include_fields is not None and json_field not in include_fields:
            continue
        idx = _opt_col(headers, xlsx_name)
        if idx is not None:
            field_cols.append((idx, json_field))
        else:
            missing.append(xlsx_name)

    if missing:
        print(f"  NOTE: skipped columns not present in this XLSX: {', '.join(missing)}")

    if not field_cols:
        print(f"ERROR: no requested prose columns found in {xlsx_path.name}")
        sys.exit(2)

    controls: dict[str, dict] = {}
    for row in rows[1:]:
        if rec_col >= len(row):
            continue
        rec_raw = row[rec_col]
        if rec_raw is None:
            continue
        rec = str(rec_raw).strip()
        if not re.match(r'^\d+\.\d+', rec):
            continue
        if rec in controls:
            # Multi-row presence (some XLSX exports duplicate per profile);
            # keep the first non-empty value seen.
            continue
        entry: dict[str, str] = {}
        for idx, field in field_cols:
            text = _cell_text(row[idx]) if idx < len(row) else ""
            if text:
                entry[field] = text
        if entry:
            controls[rec] = entry

    return controls


def write_output(framework_key: str, source_name: str, controls: dict, out_path: Path) -> None:
    payload = OrderedDict([
        ("schemaVersion", SCHEMA_VERSION),
        ("framework", framework_key),
        ("source", source_name),
        ("license", "CC BY-NC-SA 4.0 + CIS SecureSuite member agreement (internal use only)"),
        ("_warning",
         "Do NOT commit. Do NOT redistribute publicly. CIS member terms permit "
         "internal use only. See LICENSES/CIS-CONSUMER-SIDE.md for the full posture."),
        ("controls", OrderedDict(sorted(controls.items(), key=lambda kv: [
            int(p) if p.isdigit() else p for p in kv[0].split(".")
        ]))),
    ])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    field_counts: dict[str, int] = {f: 0 for f in COLUMN_MAP.values()}
    for entry in controls.values():
        for field in entry:
            field_counts[field] = field_counts.get(field, 0) + 1
    print(f"  Written: data/{out_path.name}")
    print(f"  {len(controls)} recommendations imported.")
    print(f"  Field population: {field_counts}")


def select_sources(args: argparse.Namespace) -> dict[str, Path]:
    """{framework key: XLSX} to import, from --file, --benchmark or --cis-dir."""
    if args.file is not None:
        if not args.file.exists():
            print(f"ERROR: file not found: {args.file}")
            sys.exit(1)
        key = args.benchmark
        if key is None:
            detected = detect_benchmark(args.file.name)
            if detected is None:
                print(f"ERROR: can't tell the benchmark from the name '{args.file.name}'.")
                print("       Name the framework key with --benchmark, e.g. --benchmark cis-edge-v5.")
                sys.exit(2)
            key = detected[0]
        return {key: args.file}

    if not args.cis_dir.is_dir():
        print(f"ERROR: directory not found: {args.cis_dir}")
        print("       Point --cis-dir at the folder with your CIS spreadsheets, or name one with --file.")
        sys.exit(1)
    found = find_benchmarks(args.cis_dir)
    if args.benchmark is not None:
        if args.benchmark not in found:
            print(f"ERROR: no spreadsheet for '{args.benchmark}' in {args.cis_dir}")
            print(f"       Found: {', '.join(found) or 'none'}")
            sys.exit(1)
        return {args.benchmark: found[args.benchmark]}
    if not found:
        print(f"ERROR: no CIS benchmark spreadsheets in {args.cis_dir}")
        print("       Expected names like CIS_Microsoft_365_Foundations_Benchmark_v7.0.0.xlsx.")
        sys.exit(1)
    return found


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--cis-dir",
        type=Path,
        default=DEFAULT_CIS_DIR,
        help="Directory containing the CIS spreadsheets (default: %(default)s)",
    )
    parser.add_argument(
        "--benchmark",
        type=str,
        default=None,
        help="Framework key to import, e.g. cis-m365-v7. Default: every benchmark found in --cis-dir.",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="Import this spreadsheet; the framework key comes from its name unless --benchmark is given.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List the benchmarks found in --cis-dir and exit.",
    )
    parser.add_argument(
        "--include",
        type=str,
        default=None,
        help="Comma-separated subset of fields to import: "
             "description,rationale,impact,remediation,audit,additionalInfo. "
             "Default: all fields.",
    )
    args = parser.parse_args()

    if args.benchmark is not None and not re.match(r"^cis-[a-z0-9-]*[a-z0-9]$", args.benchmark):
        print(f"ERROR: --benchmark must be a framework key such as cis-m365-v7, not '{args.benchmark}'")
        sys.exit(2)

    include_fields: set[str] | None = None
    if args.include is not None:
        include_fields = {f.strip() for f in args.include.split(",") if f.strip()}
        valid = set(COLUMN_MAP.values())
        unknown = include_fields - valid
        if unknown:
            print(f"ERROR: --include has unknown fields: {', '.join(sorted(unknown))}")
            print(f"       Valid: {', '.join(sorted(valid))}")
            sys.exit(2)

    sources = select_sources(args)
    if args.list:
        for key, path in sources.items():
            print(f"{key:28s} {path.name}")
        return

    print("=" * 72)
    print("  LICENSING NOTICE")
    print("=" * 72)
    print("  This script extracts CIS-authored prose from your licensed copy of")
    print("  a CIS Benchmark. The output files are gitignored and must NOT be")
    print("  committed or redistributed publicly. CIS SecureSuite member terms")
    print("  permit internal use only. See LICENSES/CIS-CONSUMER-SIDE.md.")
    print("=" * 72)

    for key, xlsx_path in sources.items():
        print()
        print(f"{key}: reading {xlsx_path.name}")
        controls = import_prose(xlsx_path, include_fields)
        write_output(key, xlsx_path.name, controls, output_path(key))

    print()
    print("Done. The output is gitignored. Re-run scripts/Build-Registry.py to")
    print("merge into your local registry build.")


if __name__ == "__main__":
    main()
