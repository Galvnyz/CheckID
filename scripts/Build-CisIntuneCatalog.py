"""Build the Intune baseline rule catalogs for CIS benchmarks.

A rule catalog lets a consumer score Intune policies one CIS recommendation at a
time. Each rule holds facts only: the recommendation number, short title, profile,
the Graph settingDefinitionId that implements it, and the values that pass.

Reads (all licensed, none of it committed; see LICENSES/CIS-CONSUMER-SIDE.md):
  - the benchmark XLSX
  - the CIS build kit: Settings Catalog policies exported as Graph
    configurationPolicies JSON

Reads from the repo:
  - scripts/cis-intune-overrides.json   reviewed decisions the script can't derive

Produces, for each benchmark key:
  - data/baselines/<framework-key>.json

How a rule is derived:
  1. A kit policy lists the recommendations it covers. The script pairs each one
     with a setting in that policy by comparing names, registry paths and order.
     A pair that scores low stops the build until someone reviews it and pins it
     in the overrides file ("setting").
  2. The passing value comes from the kit. Titles that allow a range ("14 or
     more", "4 or fewer, but not 0") turn integers into a range. A title that
     allows several choices stops the build until the accepted options are listed
     in the overrides file ("accept").
  3. A recommendation without a kit setting is a manual rule, with a reason.

Usage:
    python scripts/Build-CisIntuneCatalog.py --source-dir path/to/licensed
    python scripts/Build-CisIntuneCatalog.py --source-dir path/to/licensed \\
        --benchmark cis-intune-win11-v5 --explain
"""

import argparse
import importlib.util
import json
import re
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OVERRIDES_PATH = Path(__file__).resolve().parent / "cis-intune-overrides.json"
OUT_DIR = REPO_ROOT / "data" / "baselines"
SG_CSV_NAME = "CIS_Controls_v8.1_Mapping_to_NIST_SP_800-53_Rev5.csv"

SCHEMA_VERSION = "1.0.0"
MIN_SCORE = 2.0

# framework key -> what to read. kit is a folder below --source-dir.
BENCHMARKS = {
    "cis-intune-win11-v5": {
        "label": "CIS Microsoft Intune for Windows 11 Benchmark v5.0.1",
        "version": "5.0.1",
        "platform": "windows10",
        "xlsx": "CIS_Microsoft_Intune_for_Windows_11_Benchmark_v5.0.1.xlsx",
        "kit": "kit_IntuneWindows11v5.0.1",
    },
    "cis-intune-defender-av-v1": {
        "label": "CIS Microsoft Intune for Microsoft Defender Antivirus Benchmark v1.0.1",
        "version": "1.0.1",
        "platform": "windows10",
        "xlsx": "CIS_Microsoft_Intune_for_Microsoft_Defender_Antivirus_Benchmark_v1.0.1.xlsx",
        "kit": "kit_IntuneForDefenderv1.0.1",
    },
}

# Well-known accounts, so that a rule accepts the SID or the name.
PRINCIPALS = {
    "*S-1-5-32-544": ["Administrators", "BUILTIN\\Administrators"],
    "*S-1-5-32-545": ["Users", "BUILTIN\\Users"],
    "*S-1-5-32-546": ["Guests", "BUILTIN\\Guests"],
    "*S-1-5-32-555": ["Remote Desktop Users", "BUILTIN\\Remote Desktop Users"],
    "*S-1-5-113": ["Local account", "NT AUTHORITY\\Local account"],
    "*S-1-5-19": ["LOCAL SERVICE", "NT AUTHORITY\\LOCAL SERVICE"],
    "*S-1-5-20": ["NETWORK SERVICE", "NT AUTHORITY\\NETWORK SERVICE"],
    "*S-1-5-6": ["SERVICE", "NT AUTHORITY\\SERVICE"],
    "*S-1-5-80": ["*S-1-5-80-3139157870-2983391045-3678747466-658725712-1809340420",
                  "NT SERVICE\\WdiServiceHost"],
    "*S-1-5-90-0": ["Window Manager\\Window Manager Group"],
    "*S-1-5-99": ["*S-1-5-99-216390572-1995538116-3857911515-2404958512-2623887229",
                  "RESTRICTED SERVICES\\PrintSpoolerService"],
}
NO_ONE = "(<![CDATA[]]>)"


@dataclass
class KitSetting:
    """One leaf setting in a kit policy."""
    id: str
    kind: str                       # choice | integer | string | collection
    value: object
    parent: str | None = None
    children: list[str] = field(default_factory=list)


def _load_crosswalk_builder():
    """Reuse the workbook parser from Build-CisBenchmarkCrosswalk.py."""
    path = Path(__file__).resolve().parent / "Build-CisBenchmarkCrosswalk.py"
    spec = importlib.util.spec_from_file_location("build_cis_benchmark_crosswalk", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Build kit
# ---------------------------------------------------------------------------

def flatten_setting(instance: dict, parent: str | None = None) -> list[KitSetting]:
    """Leaf settings below a Graph settingInstance, parents first. Groups are skipped."""
    kind = instance["@odata.type"].rsplit("deviceManagementConfiguration", 1)[-1]
    setting_id = instance["settingDefinitionId"]
    out: list[KitSetting] = []

    if kind == "ChoiceSettingInstance":
        value = instance["choiceSettingValue"]
        setting = KitSetting(setting_id, "choice", option_suffix(setting_id, value["value"]), parent)
        out.append(setting)
        for child in value.get("children") or []:
            found = flatten_setting(child, setting_id)
            setting.children.extend(c.id for c in found if c.parent == setting_id)
            out.extend(found)
    elif kind == "SimpleSettingInstance":
        value = instance["simpleSettingValue"]["value"]
        out.append(KitSetting(setting_id, "integer" if isinstance(value, int) else "string", value, parent))
    elif kind == "SimpleSettingCollectionInstance":
        values = [v["value"] for v in instance["simpleSettingCollectionValue"]]
        out.append(KitSetting(setting_id, "collection", values, parent))
    elif kind == "GroupSettingCollectionInstance":
        for group in instance["groupSettingCollectionValue"]:
            for child in group.get("children") or []:
                out.extend(flatten_setting(child, setting_id))
    else:
        raise SystemExit(f"ERROR: {setting_id}: unsupported setting type {kind}")
    return out


def option_suffix(setting_id: str, option_id: str) -> str:
    """'<settingDefinitionId>_1' -> '1'. Rules store the suffix, which is the same for
    the device and the user version of a setting."""
    if not option_id.startswith(setting_id + "_"):
        raise SystemExit(f"ERROR: option {option_id} does not belong to {setting_id}")
    return option_id[len(setting_id) + 1:]


def read_kit(kit_dir: Path) -> list[tuple[str, list[str], list[KitSetting]]]:
    """[(policy name, recommendation numbers, settings)] for every policy in the kit."""
    policies = []
    for path in sorted(kit_dir.rglob("*.json")):
        policy = json.loads(path.read_text(encoding="utf-8-sig"))
        if "settings" not in policy:
            continue
        recs = re.findall(r"^\s*(\d+(?:\.\d+)+)\s*$", policy.get("description") or "", re.MULTILINE)
        settings = [s for top in policy["settings"] for s in flatten_setting(top["settingInstance"])]
        policies.append((policy["name"], recs, settings))
    if not policies:
        raise SystemExit(f"ERROR: no Settings Catalog policies below {kit_dir}")
    return policies


# ---------------------------------------------------------------------------
# Pairing recommendations with settings
# ---------------------------------------------------------------------------

_STOP_WORDS = set("ensure is set to the of for and or a an in on by be with when that from this "
                  "are if not as at enable enabled disabled allow turn off".split())


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def setting_name(title: str) -> str:
    """The quoted setting name in a recommendation title."""
    title = title.replace("‘", "'").replace("’", "'")
    m = re.match(r"^Ensure '(.*?)'(?: \w+)* is set to", title) or re.match(r"^Ensure '(.*)' (?:is|to)\b", title)
    return m.group(1) if m else re.sub(r"^(?:Ensure|Configure)\s+", "", title)


def registry_names(audit: str) -> tuple[list[tuple[str, str]], list[str]]:
    """((PolicyManager area, name) pairs, registry value names) cited in an audit."""
    managed = re.findall(r"\\(?:current|Default)\\(?:Device|S-|\{)?[^\\:\n]*\\([A-Za-z_ ]+):([A-Za-z0-9_]+)", audit, re.I)
    values = re.findall(r"HK(?:LM|U|CU|EY_[A-Z_]+)\\[^\n`]*:([^\n`]+)", audit)
    clean = lambda name: name.strip().replace("_WinningProvider", "")
    return [(area, clean(name)) for area, name in managed], [clean(v) for v in values]


def score_pair(title: str, audit: str, setting: KitSetting, offset: float) -> float:
    """How well a setting ID matches a recommendation. offset is the difference in
    relative position, which separates settings with the same name."""
    tail = _norm(re.sub(r"^(?:device_|user_)?vendor_msft_(?:policy_config_)?", "", setting.id))
    last = _norm(setting.id.rsplit("_", 1)[-1])
    managed, values = registry_names(audit)
    score = 0.0
    for area, name in managed:
        if tail == _norm(area + name) or (tail.endswith(_norm(name)) and _norm(area) in tail):
            score = 6.0
    name = setting_name(title)
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if w not in _STOP_WORDS and len(w) > 1]
    if words:
        score += 3 * sum(len(w) for w in words if w in tail) / sum(len(w) for w in words)
    if _norm(name) and (_norm(name) in tail or _norm(name) == last):
        score += 3
    for value in values:
        if len(_norm(value)) > 3 and _norm(value) in tail:
            score += 1.5 * len(_norm(value)) / max(len(_norm(value)), len(last))
            break
    return score - 0.8 * abs(offset)


def pair_settings(recs: list[str], text: dict[str, tuple[str, str]], settings: list[KitSetting],
                  pinned: dict[str, str]) -> dict[str, tuple[KitSetting, float]]:
    """{recommendation: (setting, score)}. Pins win; the rest is matched best score first."""
    by_id = {s.id: s for s in settings}
    out: dict[str, tuple[KitSetting, float]] = {}
    for rec in recs:
        if rec in pinned and pinned[rec] in by_id:
            out[rec] = (by_id[pinned[rec]], float("inf"))
    used = {s.id for s, _ in out.values()}
    candidates = [
        (score_pair(*text[rec], s, i / len(recs) - j / len(settings)), rec, s)
        for i, rec in enumerate(recs) if rec not in out
        for j, s in enumerate(settings) if s.id not in used
    ]
    for score, rec, setting in sorted(candidates, key=lambda c: -c[0]):
        if rec not in out and setting.id not in used:
            out[rec] = (setting, score)
            used.add(setting.id)
    return out


# ---------------------------------------------------------------------------
# Passing values
# ---------------------------------------------------------------------------

_AT_LEAST = re.compile(r"\bor (?:more|greater|higher)\b", re.I)
_AT_MOST = re.compile(r"\bor (?:fewer|less|lower)\b", re.I)
_NOT_ZERO = re.compile(r"\bnot (?:'?0'?|Never)", re.I)
_SEVERAL = re.compile(r"\bor (?:more|greater|higher|fewer|less|lower)\b|' or '|\bOR\b|\binclude\b|\bNOT set\b"
                      r"|anything other than|\bor \w+' ?$")


def derive_test(rec: str, title: str, setting: KitSetting, accept: dict) -> OrderedDict:
    """The test a tenant value has to pass."""
    pinned = accept.get(rec)
    if pinned is not None:
        return OrderedDict(pinned)
    several = _SEVERAL.search(title)

    if setting.kind != "choice" and re.search(r"\bis configured\b|^Configure ", title):
        return OrderedDict(op="notEmpty")
    if setting.kind == "choice":
        if setting.children and re.search(r"set to '(?:Enabled|Configured): ", title):
            raise ValueError(f"{rec}: '{title}' names a value, but {setting.id} is only the on/off switch; "
                             f"pin the child setting ({', '.join(setting.children)})")
        if several:
            raise ValueError(f"{rec}: '{title}' accepts more than one option; "
                             f"list them under accept (kit value: {setting.value})")
        return OrderedDict(op="in", values=[setting.value])
    if setting.kind == "integer":
        if _AT_LEAST.search(title):
            return OrderedDict(op="range", min=setting.value)
        if _AT_MOST.search(title):
            return OrderedDict(op="range", min=1 if _NOT_ZERO.search(title) else 0, max=setting.value)
        if several:
            raise ValueError(f"{rec}: '{title}' accepts more than one value; list them under accept")
        return OrderedDict(op="equals", value=setting.value)
    if setting.kind == "collection":
        items = [[v, *PRINCIPALS.get(v, [])] for v in setting.value if v != NO_ONE]
        return OrderedDict(op="includes" if re.search(r"\binclude\b", title) else "setEquals", items=items)
    return OrderedDict(op="equals", value=setting.value)


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------

def load_overrides(path: Path = OVERRIDES_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def read_audits(xlsx_path: Path) -> dict[str, str]:
    """{recommendation: Audit Procedure}, used for pairing only and never written."""
    import openpyxl
    rows = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)["Combined Profiles"].iter_rows(values_only=True)
    headers = list(next(rows))
    rec_col, audit_col = headers.index("Recommendation #"), headers.index("Audit Procedure")
    return {str(row[rec_col]).strip(): str(row[audit_col] or "") for row in rows if row[rec_col]}


def build_rules(controls: dict, audits: dict[str, str], policies, overrides: dict) -> tuple[list, list[str], list[str]]:
    """(rules, problems, explanation lines)."""
    pins, accept = overrides.get("setting", {}), overrides.get("accept", {})
    manual, extra = overrides.get("manual", {}), overrides.get("rule", {})
    text = {rec: (c["title"], audits.get(rec, "")) for rec, c in controls.items()}
    problems: list[str] = []
    explain: list[str] = []
    paired: dict[str, KitSetting] = {}

    for name, recs, settings in policies:
        unknown = [r for r in recs if r not in controls]
        if unknown:
            problems.append(f"{name}: lists recommendations the benchmark lacks: {', '.join(unknown)}")
        # A pin can also add a recommendation the policy description forgot.
        ids = {s.id for s in settings}
        recs = [r for r in recs if r in controls] + [r for r, s in pins.items() if r not in recs and s in ids]
        for rec, (setting, score) in pair_settings(recs, text, settings, pins).items():
            explain.append(f"{score:5.1f}  {rec:<16} {controls[rec]['title'][:90]:<90} {setting.id} = {setting.value}")
            if score < MIN_SCORE:
                problems.append(f"{rec}: weak match ({score:.1f}) between '{controls[rec]['title']}' and "
                                f"{setting.id}; review it and pin it under setting")
            paired[rec] = setting

    rules = []
    for rec, control in controls.items():
        rule = OrderedDict([("controlId", rec), ("title", control["title"]), ("section", control["section"]),
                            ("profile", control["profiles"][0] if control["profiles"] else "")])
        if rec in extra:
            rule.update(extra[rec])
        elif rec in paired:
            setting = paired[rec]
            rule["evaluation"] = "settingsCatalog"
            rule["settingDefinitionId"] = setting.id
            rule["valueType"] = setting.kind
            try:
                rule["test"] = derive_test(rec, control["title"], setting, accept)
            except ValueError as exc:
                problems.append(str(exc))
                continue
        else:
            reason = manual.get(rec) or next((r for p, r in manual.items() if p.endswith(".") and rec.startswith(p)), None)
            if not reason:
                problems.append(f"{rec}: '{control['title']}' has no kit setting; pin one or give a reason under manual")
                continue
            rule["evaluation"] = "manual"
            rule["manualReason"] = reason
        if control["safeguards"]:
            rule["safeguards"] = control["safeguards"]
        if control["nist800_53"]:
            rule["nist800_53"] = control["nist800_53"]
        rules.append(rule)
    return rules, problems, explain


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source-dir", type=Path, required=True,
                        help="Folder with the benchmark XLSX files and the unzipped build kits")
    parser.add_argument("--safeguard-csv", type=Path, help=f"Path to {SG_CSV_NAME} (default: inside --source-dir)")
    parser.add_argument("--benchmark", choices=sorted(BENCHMARKS), action="append",
                        help="Framework key to build; repeat for several (default: all)")
    parser.add_argument("--explain", action="store_true", help="Print every pair with its score")
    args = parser.parse_args()

    crosswalk = _load_crosswalk_builder()
    v6 = crosswalk._load_v6_builder()
    sg_nist = v6.load_safeguard_nist(args.safeguard_csv or args.source_dir / SG_CSV_NAME)
    overrides = load_overrides()
    OUT_DIR.mkdir(exist_ok=True)
    failed = False

    for key in args.benchmark or sorted(BENCHMARKS):
        config = BENCHMARKS[key]
        xlsx_path = args.source_dir / config["xlsx"]
        controls = crosswalk.build_controls(xlsx_path, sg_nist, v6)
        rules, problems, explain = build_rules(
            controls, read_audits(xlsx_path), read_kit(args.source_dir / config["kit"]), overrides.get(key, {}))
        if args.explain:
            print("\n".join(explain))
        if problems:
            failed = True
            print(f"  {key}: {len(problems)} problem(s), nothing written")
            for problem in problems:
                print(f"    - {problem}")
            continue
        out_path = OUT_DIR / f"{key}.json"
        crosswalk.write_json(out_path, OrderedDict([
            ("schemaVersion", SCHEMA_VERSION),
            ("frameworkId", key),
            ("label", config["label"]),
            ("version", config["version"]),
            ("platform", config["platform"]),
            ("licensingNote", "CheckID-authored rules. Factual fields only: recommendation #, short title, section, "
                              "profile, setting ID, passing value, safeguards and cited controls. The CIS build kit "
                              "and CIS-authored prose are not redistributed; see LICENSES/CIS-CONSUMER-SIDE.md."),
            ("rules", rules),
        ]))
        manual_count = sum(r["evaluation"] == "manual" for r in rules)
        print(f"  {key}: {len(rules)} rules ({manual_count} manual) -> {out_path.relative_to(REPO_ROOT)}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
