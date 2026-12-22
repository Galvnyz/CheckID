"""Tests for tools/import-cis-prose.py and its merge step in Build-Registry.py (#421).

Spreadsheets here are synthetic; no benchmark text is committed.
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def importer(tmp_path, monkeypatch):
    module = _load("import_cis_prose", REPO_ROOT / "tools" / "import-cis-prose.py")
    monkeypatch.setattr(module, "OUTPUT_DIR", tmp_path / "data")
    return module


@pytest.fixture
def br():
    return _load("build_registry", REPO_ROOT / "scripts" / "Build-Registry.py")


def _write_benchmark(path: Path, rows: list[tuple], sheet: str = "Combined Profiles") -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(("Section #", "Recommendation #", "Title", "Description", "Audit Procedure"))
    for row in rows:
        ws.append(row)
    wb.save(path)
    return path


@pytest.mark.parametrize("file_name, key", [
    ("CIS_Microsoft_365_Foundations_Benchmark_v6.0.1.xlsx", "cis-m365-v6"),
    ("CIS_Microsoft_365_Foundations_Benchmark_v7.0.0.xlsx", "cis-m365-v7"),
    ("CIS_Microsoft_Dynamics_365_Power_Platform_v1.0.1.xlsx", "cis-power-platform-v1"),
    ("CIS_Microsoft_Intune_for_Windows_11_Benchmark_v5.0.1.xlsx", "cis-intune-win11-v5"),
    ("CIS_Microsoft_Intune_for_Microsoft_Defender_Antivirus_Benchmark_v1.0.1.xlsx", "cis-intune-defender-av-v1"),
    ("CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx", "cis-edge-v5"),
    ("CIS_Microsoft_Office_Enterprise_Benchmark_v2.0.0.xlsx", "cis-office-enterprise-v2"),
    ("CIS_Microsoft_Windows_Server_2025_Benchmark_v2.0.0.xlsx", "cis-windows-server-2025-v2"),
    ("CIS_Microsoft_IIS_10_Benchmark_v1.2.1.xlsx", "cis-iis-10-v1"),
])
def test_detects_framework_key(importer, file_name, key):
    assert importer.detect_benchmark(file_name)[0] == key


@pytest.mark.parametrize("file_name", [
    "CIS_Microsoft_Dynamics_365_Power_Platform_v1.0.0_Certification.xlsx",
    "CIS_Microsoft_Azure_Foundations_Benchmark_v5.0.0-Certification.xlsx",
    "Intune To GPO Mapping Windows 11 v4.0.0.xlsx",
    "CIS_Controls_v8.1_Mapping_to_NIST_SP_800-53_Rev5.xlsx",
])
def test_ignores_files_that_are_not_benchmarks(importer, file_name):
    assert importer.detect_benchmark(file_name) is None


def test_newest_version_wins(importer, tmp_path):
    for version in ("1.0.0", "1.0.10", "1.0.2"):
        _write_benchmark(tmp_path / f"CIS_Microsoft_Dynamics_365_Power_Platform_v{version}.xlsx", [])
    found = importer.find_benchmarks(tmp_path)
    assert found["cis-power-platform-v1"].name.endswith("v1.0.10.xlsx")


def test_imports_recommendations_and_skips_section_rows(importer, tmp_path, monkeypatch):
    _write_benchmark(tmp_path / "CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx", [
        ("1", None, "Section heading", "section text", None),
        ("1.2", "1.2.1", "First", "sample description", "sample audit"),
        ("1.10", "1.10.1", "Later", "other description", None),
        ("1.3", "1.3.1", "Second", None, "  "),
    ])
    monkeypatch.setattr(sys, "argv", ["import-cis-prose.py", "--cis-dir", str(tmp_path)])
    importer.main()

    payload = json.loads((tmp_path / "data" / "cis-edge-v5-authored.local.json").read_text(encoding="utf-8"))
    assert payload["framework"] == "cis-edge-v5"
    assert payload["source"] == "CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx"
    assert payload["controls"] == {
        "1.2.1": {"description": "sample description", "audit": "sample audit"},
        "1.10.1": {"description": "other description"},
    }


def test_benchmark_and_include_narrow_the_import(importer, tmp_path, monkeypatch):
    for name in ("CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx", "CIS_Microsoft_365_Foundations_Benchmark_v7.0.0.xlsx"):
        _write_benchmark(tmp_path / name, [("1", "1.1.1", "T", "sample description", "sample audit")])
    monkeypatch.setattr(sys, "argv", ["import-cis-prose.py", "--cis-dir", str(tmp_path),
                                      "--benchmark", "cis-m365-v7", "--include", "audit"])
    importer.main()

    written = [p.name for p in (tmp_path / "data").iterdir()]
    assert written == ["cis-m365-v7-authored.local.json"]
    payload = json.loads((tmp_path / "data" / written[0]).read_text(encoding="utf-8"))
    assert payload["controls"] == {"1.1.1": {"audit": "sample audit"}}


@pytest.mark.parametrize("argv, code", [
    (["--benchmark", "cis-edge-v9"], 1),
    (["--benchmark", "../escape"], 2),
    (["--file", "missing.xlsx"], 1),
    (["--include", "nonsense"], 2),
])
def test_bad_arguments_exit(importer, tmp_path, monkeypatch, argv, code):
    monkeypatch.setattr(sys, "argv", ["import-cis-prose.py", "--cis-dir", str(tmp_path), *argv])
    with pytest.raises(SystemExit) as exc:
        importer.main()
    assert exc.value.code == code


def test_sheet_without_recommendations_exits_2(importer, tmp_path):
    path = _write_benchmark(tmp_path / "CIS_Microsoft_Edge_Benchmark_v5.0.1.xlsx", [], sheet="License")
    with pytest.raises(SystemExit) as exc:
        importer.import_prose(path, None)
    assert exc.value.code == 2


def test_build_registry_merges_each_artifact_into_its_framework(br, tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "cis-m365-v6-authored.local.json").write_text(
        json.dumps({"controls": {"1.1.1": {"audit": "v6 audit"}}}), encoding="utf-8")
    (data / "cis-m365-v7-authored.local.json").write_text(
        json.dumps({"controls": {"1.1.1": {"audit": "v7 audit", "impact": "", "unknown": "x"}}}), encoding="utf-8")
    (data / "cis-edge-v5-authored.local.json").write_text(
        json.dumps({"controls": {"1.2.1": {"audit": "edge audit"}}}), encoding="utf-8")

    checks = [
        {"checkId": "A-B-001", "frameworks": {"cis-m365-v6": {"controlId": "1.1.1"}, "cis-m365-v7": {"controlId": "1.1.1"}}},
        {"checkId": "A-B-002", "frameworks": {"cis-m365-v7": {"controlId": "9.9.9"}, "soc2": {"controlId": "CC6.1"}}},
    ]
    merged = br.merge_cis_authored(checks, br.load_cis_authored_local(tmp_path))

    assert merged == {"cis-edge-v5": 0, "cis-m365-v6": 1, "cis-m365-v7": 1}
    assert checks[0]["frameworks"]["cis-m365-v6"]["cisAuthored"] == {"audit": "v6 audit"}
    assert checks[0]["frameworks"]["cis-m365-v7"]["cisAuthored"] == {"audit": "v7 audit"}
    assert "cisAuthored" not in checks[1]["frameworks"]["cis-m365-v7"]


def test_build_registry_is_a_no_op_without_artifacts(br, tmp_path):
    (tmp_path / "data").mkdir()
    assert br.load_cis_authored_local(tmp_path) == {}


def test_every_output_path_is_gitignored(importer):
    keys = [f"{stem}-v1" for stem in importer.BENCHMARK_STEMS.values()] + ["cis-iis-10-v1"]
    paths = [f"data/{importer.output_path(key).name}" for key in keys] + ["data/registry.local.json"]
    result = subprocess.run(["git", "check-ignore", *paths], cwd=REPO_ROOT, capture_output=True, text=True)
    assert result.stdout.split() == paths
