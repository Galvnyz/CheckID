"""The Python code in docs/CONSUMER-GUIDE.md and the numbered pages of docs/consumer-guide/ works against stand-in services."""

import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "docs" / "CONSUMER-GUIDE.md"
PAGES = sorted((ROOT / "docs" / "consumer-guide").glob("0*.md"))
AUDITS = [
    path for path in sorted((ROOT / "docs" / "audits").glob("*.md"))
    if "## Detection method appendix" in path.read_text(encoding="utf-8")
]


def code_blocks(path):
    return re.findall(r"^```python\n(.*?)^```", path.read_text(encoding="utf-8"), re.S | re.M)


def is_example(block):
    """Examples sign in to a real service, so they are only compiled."""
    return block.startswith("# example")


@pytest.fixture
def guide(monkeypatch):
    """Everything the guide defines, in one namespace, with waits recorded instead of slept."""
    import types

    module = types.ModuleType("consumer_guide")
    monkeypatch.setitem(sys.modules, "consumer_guide", module)
    for path in [GUIDE, *PAGES]:
        for block in code_blocks(path):
            if not is_example(block):
                exec(compile(block, path.name, "exec"), module.__dict__)
    module.waits = []
    monkeypatch.setattr(module.time, "sleep", module.waits.append)
    return module


class Response:
    def __init__(self, body=None, status=200, headers=None):
        self.status_code, self.headers, self.body = status, headers or {}, body

    def json(self):
        if isinstance(self.body, ValueError):
            raise self.body
        return self.body


class Session:
    """Returns the given responses in order and records each request."""

    def __init__(self, *responses):
        self.responses, self.requests = list(responses), []

    def request(self, method, url, **kwargs):
        self.requests.append((method, url, kwargs))
        return self.responses.pop(0)


def test_every_page_has_code_that_compiles():
    for path in [GUIDE, *PAGES]:
        blocks = code_blocks(path)
        assert blocks, f"{path.name} has no Python"
        for block in blocks:
            compile(block, path.name, "exec")


def test_graph_reads_every_page_including_an_empty_one(guide):
    link = "https://graph.microsoft.com/v1.0/users?$skiptoken=abc"
    session = Session(
        Response({"value": [{"id": 1}], "@odata.nextLink": link}),
        Response({"value": [], "@odata.nextLink": link + "d"}),
        Response({"value": [{"id": 2}]}),
    )
    result = guide.read_graph(session, "/v1.0/users")
    assert (result.outcome, result.items) == ("ok", [{"id": 1}, {"id": 2}])
    assert [url for _, url, _ in session.requests] == ["https://graph.microsoft.com/v1.0/users", link, link + "d"]


def test_a_failed_page_returns_no_items(guide):
    session = Session(
        Response({"value": [{"id": 1}], "@odata.nextLink": "https://graph.microsoft.com/next"}),
        Response({"error": {"code": "generalException"}}, 500),
    )
    result = guide.read_graph(session, "/v1.0/users")
    assert (result.outcome, result.items) == ("failed", [])
    assert "500" in result.reason


def test_the_token_is_not_sent_to_another_host(guide):
    session = Session(Response({"value": [{"id": 1}], "@odata.nextLink": "https://example.com/next"}))
    result = guide.read_graph(session, "/v1.0/users")
    assert (result.outcome, result.items, len(session.requests)) == ("failed", [], 1)


def test_waits_as_long_as_the_service_asks(guide):
    session = Session(Response(status=429, headers={"Retry-After": "17"}), Response({"value": []}))
    assert guide.read_graph(session, "/v1.0/users").outcome == "ok"
    assert guide.waits == [17]


def test_waits_longer_each_time_without_a_header_and_then_gives_up(guide):
    session = Session(*[Response({}, 429) for _ in range(5)])
    assert guide.read_graph(session, "/v1.0/identity/conditionalAccess/policies").outcome == "failed"
    assert [int(wait) for wait in guide.waits] == [2, 4, 8, 16]


@pytest.mark.parametrize("status, error, outcome", [
    (401, {"code": "InvalidAuthenticationToken"}, "denied"),
    (403, {"code": "Authorization_RequestDenied"}, "denied"),
    (403, {"code": "Authentication_RequestFromNonPremiumTenantOrB2CTenant"}, "unlicensed"),
    (400, {"code": "AadPremiumLicenseRequired"}, "unlicensed"),
    (400, {"code": "BadRequest", "message": "Request not applicable to target tenant."}, "unlicensed"),
    (404, {"code": "Request_ResourceNotFound"}, "absent"),
    (400, {"code": "BadRequest"}, "failed"),
])
def test_graph_errors(guide, status, error, outcome):
    result = guide.read_graph(Session(Response({"error": error}, status)), "/v1.0/x")
    assert (result.outcome, result.items) == (outcome, [])
    assert str(status) in result.reason


def test_an_error_without_json_is_still_classified(guide):
    assert guide.read_graph(Session(Response(ValueError("no JSON"), 403)), "/v1.0/x").outcome == "denied"


def test_cloud_apps_pages_paces_and_drops_repeats(guide):
    session = Session(
        Response({"data": [{"_id": "a"}, {"_id": "b"}], "hasNext": True, "total": 1}),
        Response({"data": [{"_id": "b"}, {"_id": "c"}], "hasNext": False}),
    )
    result = guide.read_cloud_apps(session, "https://t.eu.example.com/api/", "v1/alerts/")
    assert [record["_id"] for record in result.items] == ["a", "b", "c"]
    assert [kwargs["json"]["skip"] for _, _, kwargs in session.requests] == [0, 100]
    assert session.requests[0][1] == "https://t.eu.example.com/api/v1/alerts/"
    assert guide.waits == [2]


def test_cloud_apps_errors_and_page_limit(guide):
    url = "https://t.eu.example.com/api"
    assert guide.read_cloud_apps(Session(Response(status=401)), url, "subnet/").outcome == "denied"
    endless = Session(*[Response({"data": [{"_id": str(n)}], "hasNext": True}) for n in range(3)])
    result = guide.read_cloud_apps(endless, url, "subnet/", max_pages=3)
    assert (result.outcome, result.items) == ("failed", [])


def test_power_platform_follows_its_own_next_link(guide):
    session = Session(
        Response({"value": [{"name": "one"}], "nextLink": "https://api.bap.microsoft.com/next"}),
        Response({"value": [{"name": "two"}]}),
    )
    assert len(guide.read_environments(session).items) == 2
    denied = guide.read_data_policies(Session(Response(status=403)))
    assert denied.outcome == "denied" and "not registered" in denied.reason


def test_power_platform_objects(guide):
    session = Session(Response({"disableTrialEnvironmentCreationByNonAdminUsers": True}))
    assert len(guide.read_tenant_settings(session).items) == 1
    assert session.requests[0][0] == "POST"
    never_set_up = guide.read_object(Session(Response(None)), "https://api.bap.microsoft.com/x", guide.admin_classify)
    assert (never_set_up.outcome, never_set_up.items) == ("ok", [])


def test_fabric_follows_the_continuation_address(guide):
    session = Session(
        Response({"value": [{"settingName": "A"}], "continuationUri": "https://api.fabric.microsoft.com/next"}),
        Response({"value": [{"settingName": "B"}]}),
    )
    assert [item["settingName"] for item in guide.read_fabric_tenant_settings(session).items] == ["A", "B"]


def test_dlp_needs_an_enforced_policy_with_an_enabled_rule(guide):
    policies = guide.ReadResult("ok", [
        {"Name": "on", "Mode": "Enable"}, {"Name": "test", "Mode": "TestWithNotifications"},
        {"Name": "no rule", "Mode": "Enable"}, {"Name": "rule off", "Mode": "Enable"},
    ])
    rules = guide.ReadResult("ok", [
        {"ParentPolicyName": "on", "Disabled": False}, {"ParentPolicyName": "test", "Disabled": False},
        {"ParentPolicyName": "rule off", "Disabled": True},
    ])
    assert [policy["Name"] for policy in guide.enforced_dlp_policies(policies, rules).items] == ["on"]
    denied = guide.ReadResult("denied", reason="role missing")
    assert guide.enforced_dlp_policies(policies, denied) is denied


@pytest.mark.skipif(not shutil.which("pwsh"), reason="needs PowerShell 7")
def test_python_reads_powershell_results(guide, tmp_path):
    results = {"rules": {"Outcome": "ok", "Items": [{"Name": "caf\u00e9"}], "Reason": ""}}
    script = tmp_path / "read.ps1"
    script.write_text(
        "Write-Output 'a banner'\n$env:RESULTS | Set-Content -Path $env:READ_OUTPUT -Encoding utf8\n", encoding="utf-8"
    )
    read = guide.run_powershell(script, {"RESULTS": json.dumps(results)})
    assert (read["rules"].outcome, read["rules"].items) == ("ok", [{"Name": "caf\u00e9"}])

    script.write_text("throw 'sign-in failed'\n", encoding="utf-8")
    assert guide.run_powershell(script, {})["error"].outcome == "failed"


def test_links_between_the_guide_and_the_audits():
    assert len(PAGES) == 5 and len(AUDITS) == 14
    for path in AUDITS:
        appendix = path.read_text(encoding="utf-8").split("## Detection method appendix", 1)[1]
        assert "../CONSUMER-GUIDE.md" in appendix, f"{path.name} does not link to the guide"
        assert "../consumer-guide/" in appendix, f"{path.name} does not link to a page"
    for path in [GUIDE, *PAGES, *AUDITS]:
        for target in re.findall(r"\]\((?!https?:|#)([^)#]+)", path.read_text(encoding="utf-8")):
            assert (path.parent / target).exists(), f"{path.name} links to {target}, which is not there"
