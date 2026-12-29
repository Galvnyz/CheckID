#!/usr/bin/env python3
"""Check that the CheckID registry a tool uses has the contract version the tool was written for.

Runs in the consumer's repository through .github/workflows/consumer-contract-gate.yml.
docs/consumer-guide/contract-gate.md explains the pin file.

Usage:
    python check_consumer_pin.py --config .github/checkid-contract.yml

Exit codes: 0 = the registry fits the pin, 1 = it does not, 2 = the pin file is wrong.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

RAW = "https://raw.githubusercontent.com/Galvnyz/CheckID/{ref}/data/registry.json"
KEYS = {"pinnedMajor", "pinnedMinor", "allowMinorAhead", "checkidRef", "registryPath"}
# Registries from v3.0.0 to v3.9.0 have no contractVersion. They count as this version.
BASELINE = "1.0.0"


class PinError(Exception):
    """The pin file itself is wrong."""


def read_pin(path: Path) -> dict:
    try:
        pin = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PinError(f"{path} does not exist") from None
    if not isinstance(pin, dict):
        raise PinError(f"{path} must be a list of 'name: value' lines")
    unknown = sorted(pin.keys() - KEYS)
    if unknown:
        raise PinError(f"{path} has unknown settings: {', '.join(unknown)}")
    major = pin.get("pinnedMajor")
    if not isinstance(major, int) or isinstance(major, bool):
        raise PinError("pinnedMajor must be a whole number")
    if not isinstance(pin.get("allowMinorAhead", True), bool):
        raise PinError("allowMinorAhead must be true or false")
    if pin.get("allowMinorAhead") is False and not isinstance(pin.get("pinnedMinor"), int):
        raise PinError("allowMinorAhead: false also needs pinnedMinor")
    if bool(pin.get("checkidRef")) == bool(pin.get("registryPath")):
        raise PinError("set either checkidRef or registryPath")
    return pin


def normalize_ref(ref: str) -> str:
    """'tags/v4.0.0' and 'heads/main' become full refs. A tag name, branch or commit SHA stays as it is."""
    ref = str(ref).strip()
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", ref) or ".." in ref:
        raise PinError(f"checkidRef '{ref}' is not a tag, branch or commit")
    return f"refs/{ref}" if ref.startswith(("tags/", "heads/")) else ref


def fetch_registry(ref: str) -> dict:
    url = RAW.format(ref=normalize_ref(ref))
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise PinError(f"CheckID has no registry at '{ref}' (HTTP {error.code})") from None


def load_registry(pin: dict, root: Path) -> tuple[dict, str]:
    if pin.get("registryPath"):
        path = root / pin["registryPath"]
        if not path.is_file():
            raise PinError(f"registryPath {pin['registryPath']} does not exist. A submodule must be checked out first.")
        return json.loads(path.read_text(encoding="utf-8")), pin["registryPath"]
    return fetch_registry(pin["checkidRef"]), f"CheckID {pin['checkidRef']}"


def evaluate(pin: dict, registry: dict) -> tuple[bool, str]:
    schema = str(registry.get("schemaVersion", "0"))
    version = registry.get("contractVersion")
    if version is None:
        if int(schema.split(".")[0]) < 3:
            return False, f"This registry has schema {schema}, from before the contract. Use CheckID v3.0.0 or later."
        version = BASELINE
    major, minor = (int(part) for part in version.split(".")[:2])
    pinned = pin["pinnedMajor"]
    if major > pinned:
        return False, (f"The registry has contract {version} and this repository is written for {pinned}.x. "
                       "Something it may use was removed. Make the changes in the migration issue, then set "
                       f"pinnedMajor to {major}.")
    if major < pinned:
        return False, f"The registry has contract {version}, older than the pinned {pinned}.x. Use a newer CheckID release."
    if pin.get("allowMinorAhead") is False and minor > pin["pinnedMinor"]:
        return False, (f"The registry has contract {version} and the pin allows up to {pinned}.{pin['pinnedMinor']}. "
                       f"Review what was added, then set pinnedMinor to {minor}.")
    return True, f"Contract {version} fits the pin."


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--config", type=Path, default=Path(".github/checkid-contract.yml"))
    parser.add_argument("--root", type=Path, default=Path("."), help="folder that registryPath starts from")
    args = parser.parse_args(argv)
    try:
        pin = read_pin(args.config)
        registry, source = load_registry(pin, args.root)
        ok, message = evaluate(pin, registry)
    except PinError as error:
        print(f"::error file={args.config}::{error}")
        return 2
    print(f"Registry: {source}")
    print(message if ok else f"::error file={args.config}::{message}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
