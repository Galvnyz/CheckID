"""Tests for scripts/Build-CisIntuneCatalog.py. The kit policies and titles are synthetic."""

import importlib.util
import json
import struct
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
P = "device_vendor_msft_policy_config_"


@pytest.fixture(scope="module")
def builder():
    spec = importlib.util.spec_from_file_location("build_cis_intune_catalog", SCRIPTS / "Build-CisIntuneCatalog.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module      # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


def choice(setting_id, option, children=()):
    return {"@odata.type": "#microsoft.graph.deviceManagementConfigurationChoiceSettingInstance",
            "settingDefinitionId": setting_id,
            "choiceSettingValue": {"value": f"{setting_id}_{option}", "children": list(children)}}


def simple(setting_id, value):
    return {"@odata.type": "#microsoft.graph.deviceManagementConfigurationSimpleSettingInstance",
            "settingDefinitionId": setting_id, "simpleSettingValue": {"value": value}}


def collection(setting_id, values):
    return {"@odata.type": "#microsoft.graph.deviceManagementConfigurationSimpleSettingCollectionInstance",
            "settingDefinitionId": setting_id, "simpleSettingCollectionValue": [{"value": v} for v in values]}


def group(setting_id, children):
    return {"@odata.type": "#microsoft.graph.deviceManagementConfigurationGroupSettingCollectionInstance",
            "settingDefinitionId": setting_id, "groupSettingCollectionValue": [{"children": list(children)}]}


def control(title, profile="L1"):
    return {"title": title, "section": "Section", "profiles": [profile], "safeguards": ["4.1"], "nist800_53": ["CM-6"]}


def leaf(builder, instance):
    return builder.flatten_setting(instance)[0]


def test_flattens_children_and_groups(builder):
    flat = builder.flatten_setting(group(P + "rules", [
        choice(P + "rules_parent", "1", [simple(P + "rules_parent_size", 5)]),
        collection(P + "rules_list", ["a", "b"]),
    ]))
    assert [(s.id, s.kind, s.value, s.parent) for s in flat] == [
        (P + "rules_parent", "choice", "1", P + "rules"),
        (P + "rules_parent_size", "integer", 5, P + "rules_parent"),
        (P + "rules_list", "collection", ["a", "b"], P + "rules"),
    ]
    assert flat[0].children == [P + "rules_parent_size"]


def test_rejects_an_option_of_another_setting(builder):
    with pytest.raises(SystemExit, match="does not belong"):
        builder.option_suffix(P + "a", P + "b_1")


def test_reads_recommendation_numbers_from_the_policy_description(builder, tmp_path):
    (tmp_path / "Level 1").mkdir()
    (tmp_path / "Level 1" / "policy.json").write_text(json.dumps({
        "name": "Policy", "description": "Covers\n1.1\n 2.10.3 \nversion 5.0 text",
        "settings": [{"settingInstance": simple(P + "area_size", 5)}]}), encoding="utf-8")
    (tmp_path / "readme.json").write_text("{}", encoding="utf-8")
    [(name, recs, settings)] = builder.read_kit(tmp_path)
    assert (name, recs, [s.id for s in settings]) == ("Policy", ["1.1", "2.10.3"], [P + "area_size"])


@pytest.mark.parametrize("title, value, expected", [
    ("Ensure 'Size' is set to 'Enabled: 14 or more character(s)'", 14, {"op": "range", "min": 14}),
    ("Ensure 'Age' is set to '30 or fewer days, but not 0'", 30, {"op": "range", "min": 1, "max": 30}),
    ("Ensure 'Count' is set to '4 or fewer logon(s)'", 4, {"op": "range", "min": 0, "max": 4}),
    ("Ensure 'Hour' is set to '7'", 7, {"op": "equals", "value": 7}),
])
def test_integer_titles_become_ranges(builder, title, value, expected):
    assert dict(builder.derive_test("1.1", title, leaf(builder, simple(P + "x", value)), {})) == expected


def test_choice_takes_the_kit_option(builder):
    setting = leaf(builder, choice(P + "x", "0"))
    assert dict(builder.derive_test("1.1", "Ensure 'X' is set to 'Disabled'", setting, {})) == {"op": "in", "values": ["0"]}


def test_choice_that_allows_several_options_needs_a_reviewed_list(builder):
    setting = leaf(builder, choice(P + "x", "audit"))
    title = "Ensure 'X' is set to 'Audit' or higher"
    with pytest.raises(ValueError, match="more than one option"):
        builder.derive_test("1.1", title, setting, {})
    pinned = {"op": "in", "values": ["audit", "block"]}
    assert dict(builder.derive_test("1.1", title, setting, {"1.1": pinned})) == pinned


def test_switch_with_a_value_below_it_needs_the_child_setting(builder):
    setting = leaf(builder, choice(P + "log", "1", [simple(P + "log_size", 32768)]))
    with pytest.raises(ValueError, match="log_size"):
        builder.derive_test("1.1", "Ensure 'Log size' is set to 'Enabled: 32,768'", setting, {})


def test_user_rights_accept_sid_or_name_and_no_one(builder):
    right = leaf(builder, collection(P + "userrights_x", ["*S-1-5-32-544"]))
    test = builder.derive_test("90.1", "Ensure 'X' is set to 'Administrators'", right, {})
    assert test["op"] == "setEquals" and "Administrators" in test["items"][0] and "*S-1-5-32-544" in test["items"][0]
    nobody = leaf(builder, collection(P + "userrights_x", [builder.NO_ONE]))
    assert dict(builder.derive_test("90.2", "Ensure 'X' is set to 'No One'", nobody, {})) == {"op": "setEquals", "items": []}
    deny = builder.derive_test("90.3", "Ensure 'Deny X' to include 'Guests'",
                               leaf(builder, collection(P + "x", ["*S-1-5-32-546"])), {})
    assert deny["op"] == "includes"


def test_pairs_by_name_not_by_order(builder):
    controls = {"1.1": control("Ensure 'Allow Camera' is set to 'Not allowed'"),
                "1.2": control("Ensure 'Allow Telemetry' is set to 'Basic'", "L2")}
    settings = [leaf(builder, choice(P + "system_allowtelemetry", "1")), leaf(builder, choice(P + "camera_allowcamera", "0"))]
    rules, problems, _ = builder.build_rules(controls, {}, [("Policy", ["1.1", "1.2"], settings)], {})
    assert problems == []
    assert [(r["controlId"], r["settingDefinitionId"], r["test"]["values"], r["profile"]) for r in rules] == [
        ("1.1", P + "camera_allowcamera", ["0"], "L1"), ("1.2", P + "system_allowtelemetry", ["1"], "L2")]


def test_weak_pairs_stop_the_build_until_they_are_pinned(builder):
    controls = {"1.1": control("Ensure 'Friendly name' is set to 'Disabled'")}
    policies = [("Policy", ["1.1"], [leaf(builder, choice(P + "area_zzz", "0"))])]
    _, problems, _ = builder.build_rules(controls, {}, policies, {})
    assert len(problems) == 1 and "weak match" in problems[0]
    rules, problems, _ = builder.build_rules(controls, {}, policies, {"setting": {"1.1": P + "area_zzz"}})
    assert problems == [] and rules[0]["settingDefinitionId"] == P + "area_zzz"


def test_a_recommendation_without_a_setting_needs_a_reason(builder):
    controls = {"82.1": control("Ensure 'Some Service' is set to 'Disabled'")}
    _, problems, _ = builder.build_rules(controls, {}, [], {})
    assert "no kit setting" in problems[0]
    rules, problems, _ = builder.build_rules(controls, {}, [], {"manual": {"82.": "Set by a script."}})
    assert problems == [] and rules[0]["evaluation"] == "manual" and rules[0]["manualReason"] == "Set by a script."


def test_rules_carry_no_audit_text(builder):
    controls = {"1.1": control("Ensure 'Allow Camera' is set to 'Not allowed'")}
    rules, _, _ = builder.build_rules(controls, {"1.1": "SECRET audit text"},
                                      [("Policy", ["1.1"], [leaf(builder, choice(P + "camera_allowcamera", "0"))])], {})
    assert "SECRET" not in json.dumps(rules)


# --- Benchmarks that target Group Policy (#424) ---

EDGE = "device_vendor_msft_policy_config_microsoft_edgev1~policy~microsoft_edge_"
OFFICE = "user_vendor_msft_policy_config_{app}16v2~policy~l_{app}_l_"


def registry_pol(entries):
    """A registry.pol file from (key, value name, data) with integer or text data."""
    raw = b"PReg\x01\x00\x00\x00"
    text = lambda s: s.encode("utf-16-le")
    for key, name, data in entries:
        kind, body = (4, struct.pack("<I", data)) if isinstance(data, int) else (1, text(data + "\0"))
        raw += (text("[" + key + "\0;" + name + "\0;") + struct.pack("<I", kind) + text(";")
                + struct.pack("<I", len(body)) + text(";") + body + text("]"))
    return raw


def audit(path):
    return f"Confirm the value.\n```\n{path}\n```"


def test_reads_registry_pol(builder, tmp_path):
    folder = tmp_path / "Level-1" / "{GUID}" / "Machine"
    folder.mkdir(parents=True)
    (folder / "registry.pol").write_bytes(registry_pol([
        (r"Software\Policies\Microsoft\Edge", "SomePolicy", 2),
        (r"Software\Policies\Microsoft\Edge\SomeList", "1", "passwords")]))
    assert builder.read_gpo(tmp_path) == {
        (r"software\policies\microsoft\edge", "somepolicy"): 2,
        (r"software\policies\microsoft\edge\somelist", "1"): "passwords"}


def test_rejects_another_file_format(builder, tmp_path):
    (tmp_path / "registry.pol").write_bytes(b"not a policy file")
    with pytest.raises(SystemExit, match="not a registry.pol"):
        builder.read_registry_pol(tmp_path / "registry.pol")


def test_registry_values_ignore_hive_user_and_case(builder):
    expected = [(r"software\policies\microsoft\office\16.0\word\security", "allowdde")]
    for hive in (r"HKEY_USERS\[USER SID]", "HKCU", r"HKU\[USER SID]"):
        assert builder.cited_registry_values(
            audit(hive + r"\SOFTWARE\Policies\Microsoft\Office\16.0\word\security:AllowDDE")) == expected


def test_edge_setting_comes_from_the_kit_and_value_from_the_gpo(builder):
    controls = {"1.1": control("Ensure 'Mode' is set to 'Enabled: Strict'"),
                "1.2": control("Ensure 'New policy' is set to 'Disabled'")}
    audits = {"1.1": audit(r"HKLM\SOFTWARE\Policies\Microsoft\Edge:Mode"),
              "1.2": audit(r"HKLM\SOFTWARE\Policies\Microsoft\Edge:NewPolicy")}
    gpo = {(r"software\policies\microsoft\edge", "mode"): 3, (r"software\policies\microsoft\edge", "newpolicy"): 0}
    kit = builder.flatten_setting(choice(EDGE + "mode", "1", [choice(EDGE + "mode_mode", "2")]))
    _, problems, _ = builder.build_gpo_rules(controls, audits, gpo, [("Kit", [], kit)], {})
    assert len(problems) == 1 and problems[0].startswith("1.2:")
    rules, problems, _ = builder.build_gpo_rules(controls, audits, gpo, [("Kit", [], kit)],
                                                 {"setting": {"1.2": EDGE + "newpolicy"}})
    assert problems == []
    assert [(r["settingDefinitionId"], r["test"]["values"]) for r in rules] == [
        (EDGE + "mode_mode", ["3"]), (EDGE + "newpolicy", ["0"])]


def office_case(builder, new_title):
    """The same policy in Word and Excel; the older benchmark covers both."""
    path = r"HKEY_USERS\[USER SID]\SOFTWARE\Policies\Microsoft\office\16.0\{}\security:vbawarnings"
    old = {"2.1": control("Ensure 'Macro Settings' is set to 'Enabled: Block'"),
           "2.2": control("Ensure 'Macro Settings' is set to 'Enabled: Block'")}
    old_audits = {"2.1": audit(path.format("excel")), "2.2": audit(path.format("word"))}
    kit = [s for app in ("word", "excel") for s in builder.flatten_setting(
        choice(OFFICE.format(app=app) + "macrosettings", "1",
               [choice(OFFICE.format(app=app) + "macrosettings_l_empty", "3")]))]
    return builder.build_gpo_rules({"9.9": control(new_title)}, {"9.9": audit(path.format("word"))}, {},
                                   [("Office User L1", [], kit)], {}, (old, old_audits))


def test_office_setting_is_found_through_the_older_benchmark(builder):
    rules, problems, _ = office_case(builder, "Ensure 'Macro Settings' is set to 'Enabled: Block'")
    assert problems == []
    assert rules[0]["settingDefinitionId"] == OFFICE.format(app="word") + "macrosettings_l_empty"
    assert rules[0]["test"]["values"] == ["3"]


def test_a_changed_recommendation_stops_the_build(builder):
    _, problems, _ = office_case(builder, "Ensure 'Macro Settings' is set to 'Enabled: Warn'")
    assert len(problems) == 1 and "asks for something else" in problems[0]


def test_one_switch_per_application_adds_a_child_test(builder):
    apps = [choice(P + f"area_lockdown_{app}", "1") for app in ("excel", "word", "visio")]
    settings = builder.flatten_setting(choice(P + "area_lockdown", "1", apps))
    controls = {"1.1": control("Ensure 'Lockdown' is set to 'Enabled'")}
    paired = {"1.1": settings[0]}
    rules, _ = builder.make_rules(controls, paired, {}, settings)
    assert dict(rules[0]["childTest"]) == {"op": "in", "values": ["1"]}
    settings[-1].value = "0"
    rules, _ = builder.make_rules(controls, paired, {}, settings)
    assert "childTest" not in rules[0]
