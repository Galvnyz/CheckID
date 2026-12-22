"""Build the crosswalk for a CIS benchmark other than Microsoft 365 Foundations.

The Microsoft 365 benchmarks have E3/E5 profiles and their own builders
(Build-CisM365Crosswalk.py, Build-CisM365V7Crosswalk.py). Every other CIS
benchmark workbook shares one layout: a "Combined Profiles" sheet with a Profile
column. This script turns such a workbook into a crosswalk file.

Reads:
  - the benchmark XLSX                                    (licensed, not committed)
  - CIS_Controls_v8.1_Mapping_to_NIST_SP_800-53_Rev5.csv  (safeguard -> NIST)

Produces, for each benchmark key:
  - data/<framework-key>-crosswalk.json
  - data/framework-titles.json, section <framework-key>

Only factual fields are written: recommendation #, title, section, profile,
assessment status, CIS safeguards, cited NIST controls and reference URLs.
CIS-authored prose stays out of the repo; see LICENSES/CIS-CONSUMER-SIDE.md.

Usage:
    python scripts/Build-CisBenchmarkCrosswalk.py --cis-dir path/to/xlsx
    python scripts/Build-CisBenchmarkCrosswalk.py --cis-dir path/to/xlsx \\
        --safeguard-csv path/to/CIS_Controls_v8.1_Mapping_to_NIST_SP_800-53_Rev5.csv \\
        --benchmark cis-power-platform-v1
"""

import argparse
import importlib.util
import json
import re
from collections import OrderedDict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CIS_DIR = REPO_ROOT.parent / "SecFrame" / "CIS"
SG_CSV_NAME = "CIS_Controls_v8.1_Mapping_to_NIST_SP_800-53_Rev5.csv"
TITLES_PATH = REPO_ROOT / "data" / "framework-titles.json"

SCHEMA_VERSION = "1.0.0"

# framework key -> benchmark workbook. Add a line to support another benchmark.
BENCHMARKS = {
    "cis-power-platform-v1": "CIS_Microsoft_Dynamics_365_Power_Platform_v1.0.1.xlsx",
}


def _load_v6_builder():
    """Reuse the cell parsers from Build-CisM365Crosswalk.py."""
    path = Path(__file__).resolve().parent / "Build-CisM365Crosswalk.py"
    spec = importlib.util.spec_from_file_location("build_cis_m365_crosswalk", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_profile(value) -> str:
    """'Level 1 (L1) - General Use' -> 'L1', 'BitLocker (BL)' -> 'BL'."""
    text = str(value or "").strip()
    m = re.search(r"\(([A-Z0-9]{2,3})\)", text)
    if m:
        return m.group(1)
    m = re.match(r"^Level (\d)\b", text)
    return f"L{m.group(1)}" if m else ""


def parse_cited_nist(value) -> list[str]:
    """NIST SP 800-53 Rev 5 controls cited in a References cell, in order.

    CIS writes them as ':NIST SP 800-53:rev5:AC-6 (10):'. A trailing part letter
    ('AU-12 a') is dropped, because the registry maps whole controls.
    """
    out: list[str] = []
    for family, number, enhancement in re.findall(
            r"NIST SP 800-53:\s*rev5:\s*([A-Z]{2})-(\d+)(?:\s*\((\d+)\))?", str(value or "")):
        control = f"{family}-{number}" + (f"({enhancement})" if enhancement else "")
        if control not in out:
            out.append(control)
    return out


def parse_reference_urls(value, parse_references) -> list[dict]:
    """Reference URLs without the control citations CIS appends to them."""
    text = re.sub(r":(?:NIST|GRID|CCE)\b.*?(?=https?://|$)", "", str(value or ""), flags=re.DOTALL)
    return parse_references(text)


def clean_title(value) -> str:
    """Drop the '(L1) ' prefix and collapse stray whitespace."""
    title = re.sub(r"^\((?:L\d|BL|NG)\)\s*", "", str(value or "").strip())
    return re.sub(r"\s+", " ", title)


def build_controls(xlsx_path: Path, sg_nist: dict[str, list[str]], v6) -> dict:
    import openpyxl
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    rows = wb["Combined Profiles"].iter_rows(values_only=True)
    headers = next(rows)
    col = {name: i for i, name in enumerate(headers) if name}
    for required in ("Section #", "Recommendation #", "Profile", "Title", "Assessment Status"):
        if required not in col:
            raise SystemExit(f"ERROR: {xlsx_path.name} has no '{required}' column")

    controls: dict = OrderedDict()
    # A recommendation can follow the subsections of its own section, so the heading above
    # it is not always its section: look the section up by number.
    section = ""
    headings: dict[str, str] = {}
    for row in rows:
        rec = str(row[col["Recommendation #"]] or "").strip()
        if not re.match(r"^\d+(\.\d+)+$", rec):
            section = re.sub(r"\s+", " ", str(row[col["Title"]] or "").strip()) or section
            headings[str(row[col["Section #"]] or "").strip()] = section
            continue

        profile = parse_profile(row[col["Profile"]])
        if rec in controls:
            if profile and profile not in controls[rec]["profiles"]:
                controls[rec]["profiles"].append(profile)
            continue

        safeguards: list[str] = []
        for ig in ("1", "2", "3"):
            index = col.get(f"CIS Safeguards {ig} (v8)")
            if index is None:
                continue
            for sg in v6._parse_safeguards_cell(row[index]):
                # 0.0 is CIS's marker for "no safeguard applies".
                if sg != "0.0" and sg not in safeguards:
                    safeguards.append(sg)

        references = row[col["References"]] if "References" in col else ""
        nist = parse_cited_nist(references)
        for sg in safeguards:
            nist.extend(n for n in sg_nist.get(sg, []) if n not in nist)

        entry = OrderedDict([
            ("title", clean_title(row[col["Title"]])),
            ("section", headings.get(rec.rsplit(".", 1)[0], section)),
            ("sectionNumber", int(rec.split(".")[0])),
            ("profiles", [profile] if profile else []),
            ("assessmentStatus", str(row[col["Assessment Status"]] or "").strip()),
            ("safeguards", safeguards),
            ("nist800_53", nist),
        ])
        urls = parse_reference_urls(references, v6._parse_references)
        if urls:
            entry["references"] = urls
        controls[rec] = entry
    return controls


def write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cis-dir", type=Path, default=DEFAULT_CIS_DIR,
                        help="Directory holding the benchmark XLSX files (default: %(default)s)")
    parser.add_argument("--safeguard-csv", type=Path,
                        help=f"Path to {SG_CSV_NAME} (default: inside --cis-dir)")
    parser.add_argument("--benchmark", choices=sorted(BENCHMARKS), action="append",
                        help="Framework key to build; repeat for several (default: all)")
    args = parser.parse_args()

    sg_csv = args.safeguard_csv or args.cis_dir / SG_CSV_NAME
    if not sg_csv.exists():
        raise SystemExit(f"ERROR: file not found: {sg_csv}")
    v6 = _load_v6_builder()
    sg_nist = v6.load_safeguard_nist(sg_csv)
    titles = json.loads(TITLES_PATH.read_text(encoding="utf-8"))

    for key in args.benchmark or sorted(BENCHMARKS):
        xlsx_path = args.cis_dir / BENCHMARKS[key]
        if not xlsx_path.exists():
            raise SystemExit(f"ERROR: file not found: {xlsx_path}")
        controls = build_controls(xlsx_path, sg_nist, v6)
        if not controls:
            raise SystemExit(f"ERROR: no recommendations found in {xlsx_path.name}")
        out_path = REPO_ROOT / "data" / f"{key}-crosswalk.json"
        write_json(out_path, OrderedDict([
            ("schemaVersion", SCHEMA_VERSION),
            ("source", f"{xlsx_path.name} + {SG_CSV_NAME}"),
            ("derivation", "NIST 800-53 R5 controls cited by the recommendation, "
                           "then CIS Controls v8 safeguard -> NIST 800-53 R5"),
            ("licensingNote", "Factual fields only (recommendation #, title, section, profile, "
                              "assessment status, safeguards, cited controls, reference URLs). "
                              "CIS-authored prose is not redistributed; see LICENSES/CIS-CONSUMER-SIDE.md."),
            ("controls", controls),
        ]))
        titles[key] = OrderedDict((rec, c["title"]) for rec, c in controls.items())
        print(f"  {key}: {len(controls)} recommendations -> {out_path.relative_to(REPO_ROOT)}")

    write_json(TITLES_PATH, OrderedDict(sorted(titles.items())))
    print(f"  Updated: {TITLES_PATH.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
