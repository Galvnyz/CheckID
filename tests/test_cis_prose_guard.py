"""Tests for the CIS prose guard and title-derived descriptions (#420)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from cis_derived_description import description_from_title  # noqa: E402

_spec = importlib.util.spec_from_file_location("validate_no_cis_prose", SCRIPTS / "Validate-NoCisProse.py")
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)


def test_ensure_that_title():
    assert description_from_title("Ensure that soft delete is enabled") == "Checks that soft delete is enabled."


def test_ensure_quoted_setting_title():
    title = "Ensure 'Enforce password history' is set to '24 or more password(s)'"
    assert description_from_title(title) == "Checks that 'Enforce password history' is set to '24 or more password(s)'."


def test_configure_title():
    assert description_from_title("Configure 'Accounts: Rename guest account'") == (
        "Checks that 'Accounts: Rename guest account' is configured as the benchmark recommends."
    )


def test_verb_title_and_legacy_prefix():
    assert description_from_title("Minimize access to secrets") == "Checks the recommendation to minimize access to secrets."
    assert description_from_title("[Legacy] Ensure that VHDs are Encrypted") == "[Legacy] Checks that VHDs are Encrypted."


def test_other_title():
    assert description_from_title("The default namespace should not be used") == "Checks: The default namespace should not be used."


def test_guard_flags_markers_and_length():
    check = {
        "checkId": "WIN-TEST-001",
        "collector": "AzAssess",
        "scf": {"controlDescription": "x " * 200 + "The recommended state for this setting is: `Enabled`."},
    }
    problems = guard.problems_in(check)
    assert any("recommended state" in p for p in problems)
    assert any("chars >" in p for p in problems)


def test_guard_passes_title_derived():
    check = {
        "checkId": "WIN-TEST-002",
        "collector": "AzAssess",
        "scf": {"controlDescription": description_from_title("Ensure 'Guest account status' is set to 'Disabled'")},
    }
    assert guard.problems_in(check) == []


def test_repository_data_is_clean():
    assert guard.main([]) == 0
