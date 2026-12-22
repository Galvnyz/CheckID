"""Tests for scripts/Build-CisBenchmarkCrosswalk.py. The workbook is synthetic."""

import importlib.util
import json
from pathlib import Path

import openpyxl
import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


@pytest.fixture(scope="module")
def builder():
    spec = importlib.util.spec_from_file_location(
        "build_cis_benchmark_crosswalk", SCRIPTS / "Build-CisBenchmarkCrosswalk.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HEADERS = ["Section #", "Recommendation #", "Profile", "Title", "Assessment Status", "Description",
           "Rationale Statement", "CIS Safeguards 1 (v8)", "CIS Safeguards 2 (v8)", "References", "Default Value"]


def write_workbook(path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Combined Profiles"
    for row in [HEADERS, *rows]:
        ws.append(row)
    wb.save(path)


@pytest.fixture
def controls(builder, tmp_path):
    path = tmp_path / "bench.xlsx"
    write_workbook(path, [
        ["1", None, None, "Section One", None, "SECRET", None, None, None, None, None],
        ["1", "1.1", "Level 1 (L1) - General Use", "(L1) Ensure 'A'  is on", "Manual", "SECRET", "SECRET",
         "3.3", "0.0", "https://example.com/a:https://example.com/b:NIST SP 800-53:rev5:AC-6 (10):NIST CSF 2.0: PR.AA-05", "SECRET"],
        ["1", "1.2", "BitLocker (BL)", "(BL) Ensure 'B'", "Automated", "SECRET", None, "0.0", None, None, None],
        ["2", None, None, "Section Two", None, None, None, None, None, None, None],
        ["2", "2.10.3", "Level 2 - Workstation", "Ensure 'C'", "Automated", None, None, None, None,
         "https://example.com/c:NIST SP 800-53:rev5:AU-12 a", None],
    ])
    return builder.build_controls(path, {"3.3": ["AC-3", "AC-6(10)"]}, builder._load_v6_builder())


def test_reads_recommendations_sections_and_profiles(controls):
    assert list(controls) == ["1.1", "1.2", "2.10.3"]
    assert [c["section"] for c in controls.values()] == ["Section One", "Section One", "Section Two"]
    assert [c["profiles"] for c in controls.values()] == [["L1"], ["BL"], ["L2"]]
    assert [c["title"] for c in controls.values()] == ["Ensure 'A' is on", "Ensure 'B'", "Ensure 'C'"]
    assert controls["2.10.3"]["sectionNumber"] == 2


def test_section_comes_from_the_number_not_the_heading_above(builder, tmp_path):
    path = tmp_path / "bench.xlsx"
    write_workbook(path, [
        ["1", None, None, "Browser", None, None, None, None, None, None, None],
        ["1.1", None, None, "Downloads", None, None, None, None, None, None, None],
        ["1.1", "1.1.1", "Level 1", "Ensure 'A'", "Automated", None, None, None, None, None, None],
        ["1", "1.2", "Level 1", "Ensure 'B'", "Automated", None, None, None, None, None, None],
    ])
    found = builder.build_controls(path, {}, builder._load_v6_builder())
    assert {rec: c["section"] for rec, c in found.items()} == {"1.1.1": "Downloads", "1.2": "Browser"}


def test_separates_urls_from_cited_controls(controls):
    assert controls["1.1"]["references"] == [{"url": "https://example.com/a"}, {"url": "https://example.com/b"}]
    assert controls["1.1"]["nist800_53"] == ["AC-6(10)", "AC-3"]
    assert controls["2.10.3"]["nist800_53"] == ["AU-12"]
    assert "references" not in controls["1.2"]


def test_drops_the_no_safeguard_marker(controls):
    assert controls["1.1"]["safeguards"] == ["3.3"]
    assert controls["1.2"]["safeguards"] == []


def test_never_carries_prose(controls):
    assert "SECRET" not in json.dumps(controls)


def test_missing_column_is_an_error(builder, tmp_path):
    wb = openpyxl.Workbook()
    wb.active.title = "Combined Profiles"
    wb.active.append(["Section #", "Title"])
    wb.save(tmp_path / "bad.xlsx")
    with pytest.raises(SystemExit, match="Recommendation #"):
        builder.build_controls(tmp_path / "bad.xlsx", {}, builder._load_v6_builder())
