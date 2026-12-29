"""Tests for the content gate, the weekly report and the link check."""
import importlib.util
import json
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


metrics, references = load("Compute-EnrichmentMetrics"), load("Test-References")
REGISTRY = json.loads((ROOT / "data" / "registry.json").read_text(encoding="utf-8"))


def registry(count=20, empty=(), severity="High", **extra):
    return {"schemaVersion": "1.0.0", "dataVersion": "2026-01-01", "checks": [
        {"checkId": f"X-TEST-{n:03d}", "collector": "Entra", "frameworks": {"cis-m365-v6": {}},
         "impactRating": {"severity": severity}, "contentSource": "llm-drafted",
         "rationale": "" if n in empty else "Why.", "impact": "What.",
         "references": [{"url": "https://a.example/#x"}, {"url": "https://b.example/"}], **extra} for n in range(count)]}


def run(tmp_path, before, after, *args):
    for name, content in (("main", before), ("head", after)):
        (tmp_path / f"{name}.json").write_text(json.dumps(content))
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "Compute-EnrichmentMetrics.py"),
                           str(tmp_path / "main.json"), str(tmp_path / "head.json"), *args],
                          capture_output=True, text=True, encoding="utf-8")


def test_gate_names_the_checks_that_lost_their_rationale(tmp_path):
    result = run(tmp_path, registry(), registry(empty=(3, 4)), "--gate")
    assert result.returncode == 1
    assert "X-TEST-003, X-TEST-004" in result.stdout and "10.0 points lost" in result.stdout


def test_gate_names_new_checks_without_content(tmp_path):
    result = run(tmp_path, registry(), registry(count=22, empty=(20, 21)), "--gate")
    assert result.returncode == 1 and "X-TEST-020, X-TEST-021" in result.stdout


def test_label_turns_the_gate_into_a_warning(tmp_path):
    result = run(tmp_path, registry(), registry(empty=(3,)), "--gate", "--allow-drop")
    assert result.returncode == 0 and "::warning::" in result.stdout


@pytest.mark.parametrize("before, after, args", [
    (registry(), registry(), ["--gate"]),
    (registry(300), registry(300, empty=(1,)), ["--gate"]),          # 0.3 points, below the limit
    (registry(severity="Low"), registry(severity="Low", empty=(1, 2, 3)), ["--gate"]),
    (registry(), registry(empty=(1, 2, 3)), []),                     # without --gate it only reports
])
def test_gate_lets_other_changes_through(tmp_path, before, after, args):
    result = run(tmp_path, before, after, *args)
    assert result.returncode == 0 and "::error::" not in result.stdout


def test_missing_list_leaves_out_placeholders():
    assert metrics.missing(registry(empty=(1, 2))) == {"Entra": ["X-TEST-001", "X-TEST-002"]}
    assert metrics.missing(registry(empty=(1, 2), contentSource="placeholder")) == {}


def test_weekly_report_compares_with_the_report_before():
    first = metrics.render_weekly(registry(), "")
    assert "first report" in first and "pp)" not in first
    second = metrics.render_weekly(registry(empty=(1, 2)), first)
    assert "90.0% (18/20) (-10.0pp)" in second and "⚠️ Lower than last time" in second
    assert "Entra 2" in second
    assert metrics.render_weekly(registry(), second).count("(+10.0pp)") == 3


def test_link_check_reports_only_broken_links():
    found = references.links(registry(count=2))
    assert found == {"https://a.example/": ["X-TEST-000", "X-TEST-001"], "https://b.example/": ["X-TEST-000", "X-TEST-001"]}
    codes = {"https://a.example/": 404, "https://github.com/x": 403, "https://c.example/": 429}
    broken, untested = references.check({**found, "https://github.com/x": ["Y"], "https://c.example/": ["Y"]},
                                        ask=lambda url: codes.get(url, 200))
    assert broken == {"https://a.example/": 404} and untested == ["https://c.example/"]
    assert "| 404 | https://a.example/ | X-TEST-000, X-TEST-001 |" in references.markdown(found, broken)
    assert "All 2 links work." in references.markdown(found, {})
    report = references.markdown(found, {}, ["https://c.example/"])
    assert "1 not tested" in report and "do not work" not in report


def test_link_check_waits_when_a_site_asks_to_slow_down(monkeypatch):
    """A 429 says nothing about the page. The first run on a pull request called 132 good links broken."""
    asked = []

    class Site(BaseHTTPRequestHandler):
        def do_HEAD(self):
            asked.append(self.path)
            busy = self.path == "/busy" or asked.count(self.path) == 1
            self.send_response(429 if busy else 200)
            self.send_header("Retry-After", "1")
            self.end_headers()

        def log_message(self, *args):
            pass

    monkeypatch.setattr(references, "SLOW_DOWN_TRIES", 2)
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_port}"
        assert references.status(url + "/page") == 200
        assert references.status(url + "/busy") == 429
    finally:
        server.shutdown()
    assert asked == ["/page", "/page", "/busy", "/busy"]


def test_every_critical_and_high_check_has_content():
    assert metrics.missing(REGISTRY) == {}


def test_content_reads_as_text():
    """No empty phrases, no copied titles, no leftovers from drafting."""
    circular = re.compile(r"best practice|failure to configure|leaves the environment exposed|TODO|lorem", re.I)
    bad = [check["checkId"] for check in REGISTRY["checks"] if check.get("contentSource")
           and check["collector"] == "AzAssess" and not check.get("deprecatedFor")
           and (circular.search(check["rationale"] + check["impact"])
                or check["rationale"] == check["impact"]
                or not 90 <= len(check["rationale"]) <= 400 or not 60 <= len(check["impact"]) <= 300)]
    assert bad == []


def test_references_have_a_url_or_a_citation_and_a_title():
    for check in REGISTRY["checks"]:
        urls = [reference.get("url") for reference in check.get("references", [])]
        assert len(urls) == len(set(urls)), check["checkId"]
        assert all(reference.get("title") for reference in check.get("references", []) if reference.get("url")), check["checkId"]


def test_critical_and_high_checks_explain_themselves():
    missing = [
        check["checkId"] for check in REGISTRY["checks"]
        if check["impactRating"]["severity"] in ("Critical", "High") and check.get("contentSource") != "placeholder"
        and not (check.get("rationale") and check.get("impact") and len(check.get("references", [])) >= 2)
    ]
    assert missing == []


def test_a_placeholder_has_no_texts():
    wrong = [check["checkId"] for check in REGISTRY["checks"]
             if check.get("contentSource") == "placeholder" and (check.get("rationale") or check.get("impact"))]
    assert wrong == []


def test_the_build_tags_a_placeholder():
    build = load("Build-Registry")
    assert "needs-authoring" in build.derive_tags({"contentSource": "placeholder"})
    assert "needs-authoring" not in build.derive_tags({"contentSource": "llm-drafted"})
