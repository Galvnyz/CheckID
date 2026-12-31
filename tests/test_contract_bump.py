"""Contract version rules: what counts as breaking, the consumer gate and the migration issue."""

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_consumer_pin as pin_gate  # noqa: E402
import check_contract_bump as contract  # noqa: E402
import contract_migration as migration  # noqa: E402
import plan_contract_dispatch as dispatch  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"


def check(check_id, **fields):
    return {"checkId": check_id, "name": "A check", "rationale": "Why.",
            "frameworks": {"soc2": {"controlId": "CC6.1"}, "cmmc": {"controlId": "AC.L2-3.1.5"}}, **fields}


def registry(*checks, version="1.0.0"):
    return {"schemaVersion": "4.0.0", "contractVersion": version, "checks": list(checks)}


@pytest.fixture
def base():
    return registry(check("ENTRA-A-001"), check("ENTRA-B-001"))


def level_of(base, change):
    head = copy.deepcopy(base)
    change(head["checks"])
    return contract.required_level(contract.compare_checks(base, head))


@pytest.mark.parametrize("expected, change", [
    ("none", lambda checks: None),
    ("none", lambda checks: checks.reverse()),
    ("major", lambda checks: checks.pop()),
    ("major", lambda checks: checks[0]["frameworks"].pop("soc2")),
    ("minor", lambda checks: checks.append(check("ENTRA-C-001"))),
    ("minor", lambda checks: checks[0]["frameworks"].update(hipaa={"controlId": "164.308"})),
    ("minor", lambda checks: checks[0].update(deprecatedFor="ENTRA-B-001")),
    ("patch", lambda checks: checks[0].update(rationale="A better reason.")),
    ("patch", lambda checks: checks[0]["frameworks"]["soc2"].update(controlId="CC6.2")),
    ("patch", lambda checks: checks[0].pop("rationale")),
])
def test_each_registry_change_has_a_level(base, expected, change):
    assert level_of(base, change) == expected


@pytest.mark.parametrize("expected, change", [
    ("none", lambda s: s["$defs"]["check"]["properties"]["severity"].update(description="Other words")),
    ("major", lambda s: s["$defs"]["check"]["required"].remove("frameworks")),
    ("major", lambda s: s["$defs"]["check"]["properties"].pop("impact")),
    ("major", lambda s: s["$defs"]["check"]["properties"]["severity"]["enum"].remove("Low")),
    ("minor", lambda s: s["$defs"]["check"]["properties"]["severity"]["enum"].append("Critical")),
    ("minor", lambda s: s["$defs"]["check"]["properties"].update(contentSource={"type": "string"})),
])
def test_each_schema_change_has_a_level(expected, change):
    schema = {"$defs": {"check": {"required": ["checkId", "frameworks"], "properties": {
        "checkId": {"type": "string"}, "frameworks": {"type": "object"}, "impact": {"type": "string"},
        "severity": {"enum": ["Low", "High"]}}}}}
    head = copy.deepcopy(schema)
    change(head)
    assert contract.required_level(contract.compare_schemas(schema, head)) == expected


@pytest.mark.parametrize("before, after, changes, ok", [
    ("1.0.0", "1.0.0", [], True),
    ("1.0.0", "1.0.1", ["patch"], True),
    ("1.0.0", "1.0.0", ["patch"], False),
    ("1.0.0", "1.0.1", ["patch", "minor"], False),
    ("1.0.0", "1.1.0", ["patch", "minor"], True),
    ("1.0.0", "1.1.0", ["major"], False),
    ("1.4.2", "2.0.0", ["major", "minor"], True),
    ("1.4.2", "2.0.0", [], True),
    ("1.4.2", "1.4.1", [], False),
])
def test_the_version_must_move_far_enough(before, after, changes, ok):
    found = [contract.Change(level, "test", "X") for level in changes]
    assert contract.evaluate(before, after, found)[0] is ok


def test_write_sets_the_version_and_nothing_else(tmp_path, base):
    head = copy.deepcopy(base)
    head["checks"].append(check("ENTRA-C-001"))
    before, after = tmp_path / "base.json", tmp_path / "head.json"
    before.write_text(json.dumps(base, indent=2), encoding="utf-8")
    after.write_text(json.dumps(head, indent=2) + "\n", encoding="utf-8")
    assert contract.main([str(before), str(after)]) == 1
    assert contract.main([str(before), str(after), "--write", "--markdown", str(tmp_path / "r.md")]) == 0
    assert after.read_text(encoding="utf-8") == json.dumps({**head, "contractVersion": "1.1.0"}, indent=2) + "\n"
    assert "| minor | check added | `ENTRA-C-001` |" in (tmp_path / "r.md").read_text(encoding="utf-8")


def test_the_shipped_registry_only_moves_forward():
    """The same comparison as contract-bump-check.yml, where main is available."""
    shown = subprocess.run(["git", "show", "origin/main:data/registry.json"], cwd=ROOT, capture_output=True)
    if shown.returncode:
        pytest.skip("origin/main is not in this clone")
    main, here = json.loads(shown.stdout), contract.load(ROOT / "data" / "registry.json")
    assert contract.parse(contract.contract_version(here)) >= contract.parse(contract.contract_version(main))


# --- Consumer gate ---

def write_pin(tmp_path, text):
    path = tmp_path / "checkid-contract.yml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize("pin, contract_version, ok", [
    ({"pinnedMajor": 1}, "1.7.3", True),
    ({"pinnedMajor": 1}, "2.0.0", False),
    ({"pinnedMajor": 2}, "1.7.3", False),
    ({"pinnedMajor": 1, "pinnedMinor": 7, "allowMinorAhead": False}, "1.7.3", True),
    ({"pinnedMajor": 1, "pinnedMinor": 6, "allowMinorAhead": False}, "1.7.3", False),
    ({"pinnedMajor": 1}, None, True),
])
def test_gate_compares_the_pin(pin, contract_version, ok):
    data = {"schemaVersion": "3.9.0"}
    if contract_version:
        data["contractVersion"] = contract_version
    assert pin_gate.evaluate(pin, data)[0] is ok


def test_gate_refuses_a_registry_from_before_the_contract():
    assert pin_gate.evaluate({"pinnedMajor": 1}, {"schemaVersion": "2.23.0"})[0] is False


@pytest.mark.parametrize("text, message", [
    ("pinnedMajor: 1\n", "either checkidRef or registryPath"),
    ("pinnedMajor: 1\ncheckidRef: main\nregistryPath: x.json\n", "either checkidRef or registryPath"),
    ("pinnedMajor: one\ncheckidRef: main\n", "whole number"),
    ("pinnedMajor: 1\nallowMinorAhead: false\ncheckidRef: main\n", "pinnedMinor"),
    ("pinnedMajor: 1\ncheckidRef: main\npinedMinor: 2\n", "unknown settings: pinedMinor"),
    ("- 1\n", "name: value"),
])
def test_gate_explains_a_wrong_pin_file(tmp_path, capsys, text, message):
    assert pin_gate.main(["--config", str(write_pin(tmp_path, text))]) == 2
    assert message in capsys.readouterr().out


@pytest.mark.parametrize("ref, path", [
    ("tags/v4.0.0", "refs/tags/v4.0.0"), ("v4.0.0", "v4.0.0"), ("main", "main"), ("heads/main", "refs/heads/main"),
    ("8d62ad7ae0c1f1c0a1a2b3c4d5e6f708192a3b4c", "8d62ad7ae0c1f1c0a1a2b3c4d5e6f708192a3b4c"),
])
def test_gate_reads_a_tag_a_branch_and_a_commit(monkeypatch, tmp_path, ref, path):
    import io
    asked = []

    def answer(url, timeout):
        asked.append(url)
        return io.BytesIO(json.dumps(registry(version="1.2.0")).encode())

    monkeypatch.setattr(pin_gate.urllib.request, "urlopen", answer)
    assert pin_gate.main(["--config", str(write_pin(tmp_path, f"pinnedMajor: 1\ncheckidRef: {ref}\n"))]) == 0
    assert asked == [f"https://raw.githubusercontent.com/Galvnyz/CheckID/{path}/data/registry.json"]


@pytest.mark.parametrize("ref", ["../../other/repo/main", "main?x=1", "main main"])
def test_gate_refuses_an_odd_ref(ref):
    with pytest.raises(pin_gate.PinError):
        pin_gate.normalize_ref(ref)


def test_gate_reads_a_copy_in_the_repository(tmp_path):
    (tmp_path / "controls").mkdir()
    (tmp_path / "controls" / "registry.json").write_text(json.dumps(registry(version="2.0.0")), encoding="utf-8")
    config = write_pin(tmp_path, "pinnedMajor: 1\nregistryPath: controls/registry.json\n")
    assert pin_gate.main(["--config", str(config), "--root", str(tmp_path)]) == 1


# --- From a breaking change to the migration issue ---

@pytest.fixture
def breaking_report(tmp_path):
    before = registry(
        check("CA-MFA-ADMIN-001"), check("ENTRA-OLD-001", deprecatedFor="ENTRA-NEW-001"),
        check("ENTRA-GONE-001"), check("ENTRA-NEW-001"))
    after = copy.deepcopy(before)
    after["contractVersion"] = "2.0.0"
    after["checks"] = [c for c in after["checks"] if c["checkId"] not in ("ENTRA-OLD-001", "ENTRA-GONE-001")]
    after["checks"][0]["frameworks"].pop("cmmc")
    for name, data in (("prev.json", before), ("new.json", after)):
        (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")
    assert contract.main([str(tmp_path / "prev.json"), str(tmp_path / "new.json"), "--json", str(tmp_path / "report.json")]) == 0
    return tmp_path


def test_migration_issue_and_comment(breaking_report):
    where = breaking_report
    assert migration.main([str(where / "report.json"), "--pr-url", "https://github.com/Galvnyz/CheckID/pull/1",
                           "--title", str(where / "title"), "--issue", str(where / "issue"),
                           "--comment", str(where / "comment")]) == 0
    assert (where / "title").read_text() == "[CheckID] migrate to contract v2.0.0: breaking changes detected\n"
    issue, comment = (where / "issue").read_text(encoding="utf-8"), (where / "comment").read_text(encoding="utf-8")
    assert issue.startswith("<!-- checkid-contract:2.0.0 -->\n")
    assert "- check removed: 2" in issue and "- framework mapping removed: 1" in issue
    assert "pull/1" in issue and "pull/1" in comment
    assert "Set `pinnedMajor` to 2" in issue
    rows = {row.split("`")[1]: row for row in comment.splitlines() if row.startswith("| `")}
    assert "Use `ENTRA-NEW-001`" in rows["ENTRA-OLD-001"] and "CHECKID-NAMESPACES.md" in rows["ENTRA-OLD-001"]
    assert "No other check replaces it" in rows["ENTRA-GONE-001"]
    assert "Drop the `cmmc` mapping" in rows["CA-MFA-ADMIN-001"]
    assert "issues/372" in rows["CA-MFA-ADMIN-001"]


def test_a_long_migration_comment_is_cut_with_a_note():
    changes = [{"level": "major", "kind": "check removed", "subject": f"ENTRA-X-{n:03}", "detail": ""} for n in range(999)]
    text = migration.migration_comment({"newContractVersion": "2.0.0", "changes": changes}, "", {})
    assert len(text) < 65_000 and "more changes do not fit here" in text


def test_no_issue_without_a_breaking_change(tmp_path, base):
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"prevContractVersion": "1.0.0", "newContractVersion": "1.1.0", "changes": []}))
    assert migration.main([str(report), "--issue", str(tmp_path / "i"), "--comment", str(tmp_path / "c")]) == 1


def test_only_a_major_bump_is_sent_and_only_to_repositories_with_the_app():
    consumers = [{"repo": "Galvnyz/One", "dispatch": True}, {"repo": "Galvnyz/Two", "dispatch": False}]
    before, removed = registry(check("ENTRA-A-001"), check("ENTRA-B-001")), registry(check("ENTRA-A-001"), version="2.0.0")
    names, payload = dispatch.plan(before, removed, consumers, {"BEFORE": "a", "GITHUB_SHA": "b", "PR_URL": "c"})
    assert names == ["One"]
    assert payload["breakingChanges"] == ["check removed: ENTRA-B-001"]
    assert (payload["prevSha"], payload["newSha"], payload["pullRequest"]) == ("a", "b", "c")
    assert len(payload) <= 10, "GitHub allows 10 top-level fields in a client payload"
    assert dispatch.plan(before, registry(check("ENTRA-A-001"), version="1.1.0"), consumers, {})[0] == []


def test_every_audit_issue_has_its_page():
    for page in migration.AUDIT_ISSUES:
        assert (ROOT / "docs" / "audits" / f"{page}.md").is_file()


# --- Workflows ---

def test_workflows_never_put_event_text_into_a_shell_line():
    for name in ("contract-bump-check", "consumer-contract-gate", "dispatch-contract-bump", "receive-contract-bump"):
        jobs = yaml.safe_load((WORKFLOWS / f"{name}.yml").read_text(encoding="utf-8"))["jobs"]
        for job in jobs.values():
            for step in job["steps"]:
                assert not re.search(r"\$\{\{", step.get("run", "")), f"{name}: {step.get('name')}"


def test_the_receiver_takes_what_the_dispatcher_sends():
    sent = dispatch.plan(registry(check("ENTRA-A-001")), registry(check("ENTRA-A-001")), [], {})[1]
    example = (WORKFLOWS / "receive-contract-bump.yml").read_text(encoding="utf-8")
    for field in re.findall(r"client_payload\.(\w+)", example):
        assert field in sent


# --- End to end: the shell steps of receive-contract-bump.yml against a stand-in for GitHub ---

FAKE_GH = '''#!/usr/bin/env python3
import json, os, sys
store = os.environ["FAKE_GITHUB"]
data = json.load(open(store))
args = sys.argv[2:]
path, fields = args[0].split("?")[0], {}
for flag, value in zip(args, args[1:]):
    if flag == "-F":
        name, _, text = value.partition("=")
        fields[name] = open(text[1:], encoding="utf-8").read() if text.startswith("@") else text
if path.endswith("/issues") and fields:
    data["issues"].append({"number": len(data["issues"]) + 1, "comments": [], **fields})
    print(len(data["issues"]))
elif path.endswith("/issues"):
    print(json.dumps([{"number": i["number"], "body": i["body"]} for i in data["issues"]]))
elif path.endswith("/comments"):
    comments = data["issues"][int(path.split("/")[-2]) - 1]["comments"]
    if fields:
        comments.append({"id": 100 + len(comments), **fields})
    else:
        print(json.dumps(comments))
elif "/issues/comments/" in path:
    for issue in data["issues"]:
        for comment in issue["comments"]:
            if comment["id"] == int(path.split("/")[-1]):
                comment.update(fields, edited=True)
json.dump(data, open(store, "w"))
'''


@pytest.mark.skipif(sys.platform == "win32", reason="runs the shell steps of a Linux workflow")
def test_a_breaking_change_opens_one_issue_with_one_comment(breaking_report):
    import os
    import shutil

    where = breaking_report
    repo, runner, tools = where / "checkid", where / "runner", where / "bin"
    for folder in (repo / "data", runner, tools):
        folder.mkdir(parents=True)
    shutil.copytree(ROOT / "scripts", repo / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "docs" / "audits", repo / "docs" / "audits")
    shutil.copy(ROOT / "data" / "registry.schema.json", repo / "data")

    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                               *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    commits = []
    for version in ("prev.json", "new.json"):
        shutil.copy(where / version, repo / "data" / "registry.json")
        git("add", "-A")
        git("commit", "-q", "-m", version)
        commits.append(git("rev-parse", "HEAD"))

    (tools / "gh").write_text(FAKE_GH, encoding="utf-8")
    (tools / "gh").chmod(0o755)
    (where / "github.json").write_text('{"issues": []}')
    env = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "FAKE_GITHUB": str(where / "github.json"),
           "RUNNER_TEMP": str(runner), "GITHUB_WORKSPACE": str(repo), "GITHUB_STEP_SUMMARY": str(where / "summary.md"),
           "GITHUB_SERVER_URL": "https://github.com", "REPO": "Galvnyz/One", "GH_TOKEN": "x",
           "PREV": commits[0], "NEW": commits[1], "PR_URL": "https://github.com/Galvnyz/CheckID/pull/1"}
    steps = [step["run"] for step in yaml.safe_load((WORKFLOWS / "receive-contract-bump.yml").read_text(encoding="utf-8"))
             ["jobs"]["issue"]["steps"] if "run" in step]
    assert len(steps) == 2

    for _ in range(2):  # the event can arrive twice
        for step in steps:
            subprocess.run(["bash", "-eo", "pipefail", "-c", step], cwd=repo, env=env, check=True, capture_output=True)

    issues = json.loads((where / "github.json").read_text())["issues"]
    assert len(issues) == 1 and len(issues[0]["comments"]) == 1
    assert issues[0]["title"].startswith("[CheckID] migrate to contract v2.0.0")
    assert "Use `ENTRA-NEW-001`" in issues[0]["comments"][0]["body"]
    assert issues[0]["comments"][0]["edited"] is True
