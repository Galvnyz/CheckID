"""Build the CIS Microsoft 365 Foundations v7.0.0 crosswalk for CheckID.

Reads:
  - CIS_Microsoft_365_Foundations_Benchmark_v7.0.0.xlsx   (licensed, not committed)
  - CIS_Controls_v8.1_Mapping_to_NIST_SP_800-53_Rev5.csv  (safeguard -> NIST)
  - data/cis-m365-crosswalk.json                         (v6.0.1, for the v6 -> v7 map)

Produces:
  - data/cis-m365-v7-crosswalk.json   v7 recommendations (factual fields only) plus
                                      the v6 -> v7 recommendation map
  - data/framework-titles.json        cis-m365-v7 section

Only factual fields are written (recommendation #, title, section, profile, licence,
assessment status, CIS safeguards, default value, reference URLs), the same subset
as the v6 crosswalk. CIS-authored prose stays out of the repo; see
LICENSES/CIS-CONSUMER-SIDE.md.

The v6 -> v7 map matches recommendations by normalised title. v7.0.0 kept almost
every v6.0.1 number; the few reworded or renumbered ones are pinned in
V6_TO_V7_OVERRIDES after a manual review of both benchmarks.

Usage:
    python scripts/Build-CisM365V7Crosswalk.py --cis-dir path/to/CIS
"""

import argparse
import difflib
import importlib.util
import json
import re
from collections import OrderedDict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CIS_DIR = REPO_ROOT.parent / "SecFrame" / "CIS"

XLSX_NAME = "CIS_Microsoft_365_Foundations_Benchmark_v7.0.0.xlsx"
SG_CSV_NAME = "CIS_Controls_v8.1_Mapping_to_NIST_SP_800-53_Rev5.csv"

V6_CROSSWALK = REPO_ROOT / "data" / "cis-m365-crosswalk.json"
V7_CROSSWALK_OUT = REPO_ROOT / "data" / "cis-m365-v7-crosswalk.json"
TITLES_PATH = REPO_ROOT / "data" / "framework-titles.json"

SCHEMA_VERSION = "1.0.0"

# v6.0.1 recommendation -> v7.0.0 recommendation, where titles differ.
# None means v7 dropped the recommendation.
V6_TO_V7_OVERRIDES = {
    "5.1.2.2": "5.1.2.2",  # third-party integrated apps -> users cannot register applications
    "5.1.3.1": None,       # dynamic group for guest users: removed in v7
    "5.1.6.3": "5.1.6.3",  # guest invitations limited to Guest Inviter -> guest invitations limited
    "5.3.1":   "5.3.1",    # PIM used to manage roles -> role assignments activated, not assigned
    "7.3.2":   None,       # OneDrive sync restricted for unmanaged devices: removed in v7
}


def _load_v6_builder():
    """Reuse the XLSX parser from Build-CisM365Crosswalk.py (same CIS sheet layout)."""
    path = Path(__file__).resolve().parent / "Build-CisM365Crosswalk.py"
    spec = importlib.util.spec_from_file_location("build_cis_m365_crosswalk", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_profiles(xlsx_path: Path) -> dict:
    """{recommendation #: ["E3-L1", "E5-L1", ...]} from the per-profile sheets."""
    import openpyxl
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    profiles: dict = {}
    for sheet_name in wb.sheetnames:
        m = re.match(r"^(E\d+) Level (\d+)$", sheet_name)
        if not m:
            continue
        rows = wb[sheet_name].iter_rows(values_only=True)
        headers = next(rows)
        rec_col = headers.index("Recommendation #")
        for row in rows:
            rec = str(row[rec_col]).strip() if row[rec_col] else ""
            if re.match(r"^\d+\.\d+", rec):
                profiles.setdefault(rec, []).append(f"{m.group(1)}-L{m.group(2)}")
    return profiles


def _normalise(title: str) -> str:
    title = title.lower().replace("'", "").replace('"', "")
    title = re.sub(r"[^a-z0-9 ]", "", title)
    return re.sub(r"\s+", " ", title).strip()


def build_v6_to_v7(v6_controls: dict, v7_controls: dict) -> tuple[dict, list]:
    by_title = {_normalise(c["title"]): rec for rec, c in v7_controls.items()}
    mapping: dict = OrderedDict()
    removed: list = []
    for rec, control in v6_controls.items():
        if rec in V6_TO_V7_OVERRIDES:
            target = V6_TO_V7_OVERRIDES[rec]
        else:
            key = _normalise(control["title"])
            target = by_title.get(key)
            if target is None:
                close = difflib.get_close_matches(key, list(by_title), n=1, cutoff=0.9)
                target = by_title[close[0]] if close else None
            if target is None:
                raise SystemExit(
                    f"ERROR: v6 {rec} '{control['title']}' has no v7 match. "
                    "Review both benchmarks and pin it in V6_TO_V7_OVERRIDES."
                )
        if target is None:
            removed.append(rec)
        else:
            if target not in v7_controls:
                raise SystemExit(f"ERROR: override target {target} is not a v7 recommendation")
            mapping[rec] = target
    return mapping, removed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cis-dir", type=Path, default=DEFAULT_CIS_DIR,
                        help="Directory holding the v7 XLSX and the safeguard CSV (default: %(default)s)")
    args = parser.parse_args()

    xlsx_path = args.cis_dir / XLSX_NAME
    sg_csv = args.cis_dir / SG_CSV_NAME
    for p in (xlsx_path, sg_csv):
        if not p.exists():
            raise SystemExit(f"ERROR: file not found: {p}")

    v6 = _load_v6_builder()
    sg_nist = v6.load_safeguard_nist(sg_csv)
    v7_controls, v7_titles = v6.build_crosswalk(xlsx_path, sg_nist)
    print(f"  {len(v7_controls)} v7 recommendations parsed")
    for rec, profile_list in read_profiles(xlsx_path).items():
        if rec in v7_controls:
            v7_controls[rec]["profiles"] = profile_list

    v6_controls = json.loads(V6_CROSSWALK.read_text(encoding="utf-8"))["controls"]
    v6_to_v7, removed = build_v6_to_v7(v6_controls, v7_controls)
    successors = {v7: v6r for v6r, v7 in v6_to_v7.items()}
    for rec, control in v7_controls.items():
        if rec in successors:
            control["v6ControlId"] = successors[rec]
    new_in_v7 = [rec for rec in v7_controls if rec not in successors]
    print(f"  {len(v6_to_v7)} v6 recommendations carried into v7, "
          f"{len(removed)} removed, {len(new_in_v7)} new in v7")

    payload = OrderedDict([
        ("schemaVersion", SCHEMA_VERSION),
        ("source", f"{XLSX_NAME} + {SG_CSV_NAME}"),
        ("derivation", "CIS M365 v7 recommendation -> CIS Controls v8 safeguard -> NIST 800-53 R5"),
        ("licensingNote", "Factual fields only (recommendation #, title, section, profile, "
                          "assessment status, safeguards, default value, reference URLs). "
                          "CIS-authored prose is not redistributed; see LICENSES/CIS-CONSUMER-SIDE.md."),
        ("v6ToV7", v6_to_v7),
        ("removedFromV6", removed),
        ("newInV7", new_in_v7),
        ("controls", v7_controls),
    ])
    V7_CROSSWALK_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"  Written: {V7_CROSSWALK_OUT.relative_to(REPO_ROOT)}")

    titles = json.loads(TITLES_PATH.read_text(encoding="utf-8"))
    titles["cis-m365-v7"] = v7_titles
    TITLES_PATH.write_text(json.dumps(OrderedDict(sorted(titles.items())), indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(f"  Updated: {TITLES_PATH.relative_to(REPO_ROOT)} (cis-m365-v7: {len(v7_titles)} titles)")


if __name__ == "__main__":
    main()
