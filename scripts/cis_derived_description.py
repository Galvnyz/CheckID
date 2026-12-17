"""CheckID-authored check descriptions derived from a recommendation title.

CIS Benchmark prose (Description, Rationale, Impact, Audit, Remediation) must
never be committed to this public repository (see LICENSES/CIS-CONSUMER-SIDE.md).
Recommendation titles are the identifier CIS publishes for each control and are
already carried as check names, so the public `scf.controlDescription` for a
CIS-sourced check is written from the title instead of copied from the
benchmark. Consumers with a CIS SecureSuite licence can layer the original
prose back in locally via tools/import-cis-prose.py.
"""

from __future__ import annotations

import re

_VERB_RECOMMENDATIONS = (
    "Minimize", "Limit", "Prefer", "Consider", "Create", "Apply", "Restrict",
    "Encrypt", "Manage", "Use", "Enable", "Disable", "Avoid", "Do not",
)


def description_from_title(title: str) -> str:
    """Return a short CheckID-authored description for a CIS recommendation title."""
    text = (title or "").strip().rstrip(".")
    if not text:
        return ""

    prefix = ""
    legacy = re.match(r"^(\[[^\]]+\])\s*", text)
    if legacy:
        prefix = legacy.group(1) + " "
        text = text[legacy.end():]

    m = re.match(r"^Ensure\s+(?:that\s+)?(.+)$", text, flags=re.IGNORECASE)
    if m:
        return f"{prefix}Checks that {m.group(1)}."

    m = re.match(r"^Configure\s+(.+)$", text)
    if m:
        return f"{prefix}Checks that {m.group(1)} is configured as the benchmark recommends."

    for verb in _VERB_RECOMMENDATIONS:
        if text.startswith(verb + " "):
            return f"{prefix}Checks the recommendation to {text[0].lower()}{text[1:]}."

    return f"{prefix}Checks: {text}."
