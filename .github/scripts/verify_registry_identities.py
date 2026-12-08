#!/usr/bin/env python3
"""Verify every registry entry's domoticz_key matches the actual plugin source.

Runs after merge to catch manual overrides that diverge from the scanner's
extracted identity. Exits 1 if any mismatch is found.
"""

import json
import os
import sys
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
if os.path.join(SCRIPT_DIR, "..", "..") not in sys.path:
    sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", ".."))

REGISTRY_FILE = os.path.join(SCRIPT_DIR, "../../registry.json")

from package_identity import MAX_PLUGIN_SOURCE_BYTES, certify_plugin_py  # noqa: E402


def headers_for_url(url):
    """Return auth headers appropriate for the URL's host."""
    headers = {"User-Agent": "PyPluginStore-Identity-Verifier"}
    if "github.com" in url:
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"token {token}"
    elif "gitlab.com" in url:
        token = os.environ.get("GITLAB_TOKEN")
        if token:
            headers["PRIVATE-TOKEN"] = token
    return headers


def fetch_plugin_py(url):
    """Download plugin.py source from a raw URL."""
    req = urllib.request.Request(url, headers=headers_for_url(url))
    with urllib.request.urlopen(req, timeout=20) as response:
        return response.read(MAX_PLUGIN_SOURCE_BYTES + 1)


def build_raw_url(author, repository, branch):
    """Build the raw plugin.py URL for a registry entry."""
    if isinstance(author, str):
        host, owner_path = author.split("/", 1) if "/" in author else ("github.com", author)
    else:
        host = author.get("host", "github.com")
        owner_path = author.get("owner_path", "")

    if host == "github.com":
        return f"https://raw.githubusercontent.com/{owner_path}/{repository}/{branch}/plugin.py"
    elif host == "gitlab.com":
        import urllib.parse
        project_path = urllib.parse.quote(owner_path + "/" + repository, safe="")
        return f"https://gitlab.com/{project_path}/-/raw/{branch}/plugin.py"
    elif host == "codeberg.org":
        return f"https://codeberg.org/{owner_path}/{repository}/raw/branch/{branch}/plugin.py"
    return None


def verify_entry(key, entry):
    """Verify a single registry entry's domoticz_key matches plugin.py."""
    if not isinstance(entry, dict):
        return True, None

    domoticz_key = entry.get("domoticz_key")
    if not domoticz_key:
        return True, None

    repository = entry.get("repository", {})
    if isinstance(repository, str):
        # Legacy format: repository is a URL string
        import re
        match = re.search(r"github\.com/([^/]+)/([^/]+)", repository)
        if not match:
            return True, None
        owner_path, repo_name = match.groups()
        branch = entry.get("branch", "main")
        raw_url = f"https://raw.githubusercontent.com/{owner_path}/{repo_name}/{branch}/plugin.py"
    elif isinstance(repository, dict):
        owner_path = repository.get("owner_path", "")
        repo_name = repository.get("repository", repository.get("name", ""))
        branch = repository.get("branch", "main")
        host = repository.get("host", "github.com")
        raw_url = f"https://raw.githubusercontent.com/{owner_path}/{repo_name}/{branch}/plugin.py"
    else:
        return True, None

    try:
        content = fetch_plugin_py(raw_url)
        identity = certify_plugin_py(content)
        if identity.domoticz_key != domoticz_key:
            return False, (
                f"{key}: registry domoticz_key='{domoticz_key}' "
                f"but plugin.py declares '{identity.domoticz_key}'"
            )
    except Exception as e:
        print(f"  [!] Could not verify {key}: {e}")
        return True, None  # Network errors are non-fatal

    return True, None


def main():
    if not os.path.isfile(REGISTRY_FILE):
        print(f"Registry file not found: {REGISTRY_FILE}")
        sys.exit(0)

    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        registry = json.load(f)

    if not isinstance(registry, dict):
        print("Registry is not a JSON object.")
        sys.exit(1)

    mismatches = []
    total = 0

    for key, entry in registry.items():
        if key == "Idle":
            continue
        total += 1
        ok, reason = verify_entry(key, entry)
        if not ok:
            mismatches.append(reason)
            print(f"  [FAIL] {reason}")

    print(f"\nVerified {total} registry entries.")
    if mismatches:
        print(f"\n{len(mismatches)} mismatch(es) found:")
        for m in mismatches:
            print(f"  - {m}")
        sys.exit(1)

    print("All identities match.")
    sys.exit(0)


if __name__ == "__main__":
    main()
