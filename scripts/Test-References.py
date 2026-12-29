#!/usr/bin/env python3
"""Find links in registry.json that no longer work.

Reads the links that CheckID maintains: references and remediation.portal.learnUrl.
Links in frameworks.*.references come from the benchmark spreadsheets and are left out.

Usage:
    python scripts/Test-References.py data/registry.json                      # every link
    python scripts/Test-References.py data/registry.json --base main.json     # only links that main does not have
    python scripts/Test-References.py data/registry.json --markdown links.md

Always exits 0 unless --strict is given. A site can be down for a minute, so a report
is more useful than a red build.
"""
import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MARKER = "<!-- broken-links -->"
WORKERS = 6
TRIES = 3
# A site that gets many requests answers 429. That says nothing about the page.
SLOW_DOWN = 429
SLOW_DOWN_TRIES = 6
# These sites answer a script with 403 even when the page exists.
REFUSES_SCRIPTS = ("https://github.com/", "https://www.cisecurity.org/")


def links(registry: dict) -> dict[str, list[str]]:
    """{url: check IDs}, without the part after '#'."""
    found = defaultdict(list)
    for check in registry["checks"]:
        urls = [reference["url"] for reference in check.get("references", [])]
        learn = check.get("remediation", {}).get("portal", {}).get("learnUrl")
        for url in dict.fromkeys(url.split("#")[0] for url in [*urls, *([learn] if learn else [])]):
            found[url].append(check["checkId"])
    return found


class Pause:
    """All workers wait when a site asks to slow down."""

    def __init__(self):
        self.until = 0.0

    def ask(self, seconds: str | None) -> None:
        wait = int(seconds) if (seconds or "").isdigit() else 15
        self.until = max(self.until, time.monotonic() + min(max(wait, 1), 60))

    def wait(self) -> None:
        while (left := self.until - time.monotonic()) > 0:
            time.sleep(left + random.random())


pause = Pause()


def status(url: str) -> int:
    """HTTP status after redirects, or 0 when there was no answer."""
    code = tries = slowed = 0
    while tries < TRIES and slowed < SLOW_DOWN_TRIES:
        for method in ("HEAD", "GET"):
            pause.wait()
            request = urllib.request.Request(url, method=method, headers={"User-Agent": "Mozilla/5.0 (link check)"})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    return response.status
            except urllib.error.HTTPError as error:
                code = error.code
                if code in (404, 410):
                    return code
                if code == SLOW_DOWN:
                    pause.ask(error.headers.get("Retry-After"))
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                code = 0
        if code == SLOW_DOWN:
            slowed += 1
        else:
            tries += 1
            time.sleep(2 * tries)
    return code


def check(found: dict[str, list[str]], ask=status) -> tuple[dict[str, int], list[str]]:
    """{url: status} for each link that does not work, and the links that could not be tested."""
    with ThreadPoolExecutor(WORKERS) as pool:
        answers = dict(zip(found, pool.map(ask, found)))
    broken = {url: code for url, code in answers.items()
              if code not in (200, SLOW_DOWN) and not (code == 403 and url.startswith(REFUSES_SCRIPTS))}
    return broken, [url for url, code in answers.items() if code == SLOW_DOWN]


def markdown(found: dict, broken: dict[str, int], untested=()) -> str:
    lines = [MARKER, "### Reference links", ""]
    note = [f"{len(untested)} not tested, because the site limits how many requests it answers.", ""] if untested else []
    if not broken:
        tested = len(found) - len(untested)
        return "\n".join([*lines, *note, f"All {tested} {'tested ' if untested else ''}links work."]) + "\n"
    lines += [*note, f"{len(broken)} of {len(found)} links do not work.", "", "| Status | Link | Checks |", "|---:|---|---|"]
    lines += [f"| {code or 'no answer'} | {url} | {', '.join(found[url][:5])}{' and more' if len(found[url]) > 5 else ''} |"
              for url, code in sorted(broken.items())]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("registry", type=Path)
    parser.add_argument("--base", type=Path, help="leave out links that this older registry already has")
    parser.add_argument("--markdown", type=Path, help="write a report")
    parser.add_argument("--strict", action="store_true", help="exit 1 when a link does not work")
    args = parser.parse_args(argv)

    found = links(json.loads(args.registry.read_text(encoding="utf-8")))
    if args.base:
        known = links(json.loads(args.base.read_text(encoding="utf-8")))
        found = {url: ids for url, ids in found.items() if url not in known}
    broken, untested = check(found)
    print(f"{len(found)} links checked, {len(broken)} do not work, {len(untested)} not tested")
    for url, code in sorted(broken.items()):
        print(f"  {code or 'no answer'}  {url}  ({', '.join(found[url][:5])})")
    if args.markdown and (found or not args.base):
        args.markdown.write_text(markdown(found, broken, untested), encoding="utf-8")
    return 1 if broken and args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
