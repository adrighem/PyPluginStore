#!/usr/bin/env python3
"""Verify every registry package's domoticz_key matches the actual plugin source.

Runs after the scan to catch manual overrides that diverge from the identity
declared by the plugin's own root plugin.py. Exits 1 if any mismatch is found.
Fetch failures are reported but never fail the run: an unreachable forge must
not block a registry update.
"""

from concurrent.futures import ThreadPoolExecutor
import os
import sys
from typing import Any, Callable, Mapping, NamedTuple, Optional

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from cleanup_registry import (  # noqa: E402
    REGISTRY_FILE,
    CheckResult,
    check_root_plugin_py,
)
from registry_records import load_registry_file  # noqa: E402


WORKERS = 8

Checker = Callable[[str, Mapping[str, Any]], CheckResult]


class Verification(NamedTuple):
    """Outcome of comparing a registry key with the key plugin.py declares."""

    package_id: str
    status: str  # "match", "mismatch", "skipped" or "unverified"
    detail: str = ""


def verify_package(
    package_id: str,
    package: Mapping[str, Any],
    checker: Checker = check_root_plugin_py,
) -> Verification:
    """Compare one registry package's domoticz_key with its root plugin.py."""
    expected = package.get("domoticz_key")
    if not expected:
        return Verification(package_id, "skipped", "no domoticz_key in registry")

    result = checker(package_id, package)
    if result.status != "present":
        return Verification(
            package_id,
            "unverified",
            f"{result.status}: {result.reason}",
        )
    if not result.domoticz_key:
        # Release-only packages have no root plugin.py on the branch to read.
        return Verification(package_id, "skipped", result.reason)
    if result.domoticz_key != expected:
        return Verification(
            package_id,
            "mismatch",
            f"registry domoticz_key='{expected}' "
            f"but plugin.py declares '{result.domoticz_key}'",
        )
    return Verification(package_id, "match")


def verify_registry(
    registry: Mapping[str, Mapping[str, Any]],
    checker: Checker = check_root_plugin_py,
    workers: int = WORKERS,
) -> list[Verification]:
    """Verify every package in a loaded registry mapping, in registry order."""
    packages = [(key, data) for key, data in registry.items() if key != "Idle"]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(
            executor.map(lambda item: verify_package(*item, checker), packages)
        )


def main(registry_file: str = REGISTRY_FILE, checker: Optional[Checker] = None) -> int:
    results = verify_registry(
        load_registry_file(registry_file),
        checker or check_root_plugin_py,
    )
    if not results:
        print("Registry contains no packages to verify.")
        return 1

    for result in results:
        if result.status == "unverified":
            print(f"  [!] Could not verify {result.package_id}: {result.detail}")

    counts = {
        status: sum(1 for result in results if result.status == status)
        for status in ("match", "mismatch", "skipped", "unverified")
    }
    print(
        f"\nChecked {len(results)} registry packages: "
        f"{counts['match']} match, {counts['mismatch']} mismatch, "
        f"{counts['skipped']} skipped, {counts['unverified']} unverified."
    )

    mismatches = [result for result in results if result.status == "mismatch"]
    if mismatches:
        print(f"\n{len(mismatches)} mismatch(es) found:")
        for result in mismatches:
            print(f"  [FAIL] {result.package_id}: {result.detail}")
        return 1

    print("All verified identities match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
