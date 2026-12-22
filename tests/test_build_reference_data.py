"""Tests for scripts/Build-ReferenceData.py."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "Build-ReferenceData.py"
spec = importlib.util.spec_from_file_location("build_reference_data", SCRIPT)
refdata = importlib.util.module_from_spec(spec)
spec.loader.exec_module(refdata)


def entry(entry_id, classification, **extra):
    return {
        "id": entry_id,
        "displayName": f"Name of {entry_id}",
        "classification": classification,
        "source": "https://example.com/",
        "lastReviewed": "2026-01-01",
        **extra,
    }


def file_with(entries, classes):
    return {
        "lastReviewed": "2026-01-02",
        "classifications": {c: {"label": c.upper(), "description": f"About {c}"} for c in classes},
        "entries": entries,
    }


def test_role_tiers_older_layout():
    data = file_with([entry("a", "tier-0"), entry("b", "tier-1")], ["tier-0", "tier-1"])
    result = refdata.with_older_layout("role-tiers.json", data)
    assert result["tiers"] == {
        "0": {"label": "TIER-0", "description": "About tier-0", "roles": {"a": "Name of a"}},
        "1": {"label": "TIER-1", "description": "About tier-1", "roles": {"b": "Name of b"}},
    }
    assert "tiers" not in data, "the input must not change"


def test_app_ids_older_layout():
    data = file_with(
        [entry("a", "first-party-app", purpose="P"), entry("t", "owner-tenant", knownExamples=["X"])],
        ["first-party-app", "owner-tenant"],
    )
    result = refdata.with_older_layout("microsoft-first-party-appids.json", data)
    assert result["appIds"] == [{"appId": "a", "name": "Name of a", "purpose": "P"}]
    assert result["ownerTenantIds"] == [{"id": "t", "name": "Name of t", "knownExamples": ["X"]}]
    assert result["lastUpdated"] == "2026-01-02"


def test_problems_are_found():
    data = file_with(
        [
            entry("a", "known"),
            entry("A", "known"),
            entry("b", "unknown"),
            entry("c", "known", lastReviewed="2026-01-03"),
            entry("d", "known", raiseWhen=[{"test": "matches", "value": "("}]),
        ],
        ["known"],
    )
    problems = "\n".join(refdata.find_problems(data))
    assert "A: listed twice" in problems
    assert "b: class 'unknown'" in problems
    assert "c: lastReviewed is later" in problems
    assert "d: '(' is not a regular expression" in problems


def test_clean_file_has_no_problems():
    assert refdata.find_problems(file_with([entry("a", "known")], ["known"])) == []
