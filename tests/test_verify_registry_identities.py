import json

import pytest

from conftest import REPO_ROOT, load_module_from_path


@pytest.fixture(scope="module")
def verifier():
    return load_module_from_path(
        "verify_registry_identities",
        REPO_ROOT / ".github" / "scripts" / "verify_registry_identities.py",
    )


@pytest.fixture(scope="module")
def cleanup_registry(verifier):
    import cleanup_registry

    return cleanup_registry


def package(package_id, domoticz_key):
    return {
        "package_id": package_id,
        "domoticz_key": domoticz_key,
        "description": "Example",
        "repository": {
            "url": "https://github.com/owner/" + package_id,
            "branch": "main",
        },
        "platforms": [],
        "delivery": {"preferred": "git", "git_supported": True},
    }


def checker_returning(cleanup_registry, **results):
    def checker(key, data, opener=None):
        status, domoticz_key, reason = results[key]
        return cleanup_registry.CheckResult(
            key, status, domoticz_key=domoticz_key, reason=reason
        )

    return checker


def test_matching_key_is_a_match(verifier, cleanup_registry):
    checker = checker_returning(cleanup_registry, Alpha=("present", "ALPHA", ""))

    result = verifier.verify_package("Alpha", package("Alpha", "ALPHA"), checker)

    assert result.status == "match"


def test_diverging_key_is_a_mismatch(verifier, cleanup_registry):
    checker = checker_returning(cleanup_registry, Alpha=("present", "OTHER", ""))

    result = verifier.verify_package("Alpha", package("Alpha", "ALPHA"), checker)

    assert result.status == "mismatch"
    assert "'ALPHA'" in result.detail
    assert "'OTHER'" in result.detail


def test_fetch_error_is_unverified_not_a_mismatch(verifier, cleanup_registry):
    checker = checker_returning(
        cleanup_registry, Alpha=("error", "", "HTTP 503: Service Unavailable")
    )

    result = verifier.verify_package("Alpha", package("Alpha", "ALPHA"), checker)

    assert result.status == "unverified"
    assert "HTTP 503" in result.detail


def test_release_only_package_is_skipped(verifier, cleanup_registry):
    checker = checker_returning(
        cleanup_registry, Alpha=("present", "", "release-based delivery")
    )

    result = verifier.verify_package("Alpha", package("Alpha", "ALPHA"), checker)

    assert result.status == "skipped"


def write_registry(tmp_path, packages):
    registry_file = tmp_path / "registry.json"
    registry_file.write_text(
        json.dumps({"schema_version": 2, "packages": packages}),
        encoding="utf-8",
    )
    return str(registry_file)


def test_main_reads_v2_registry_and_fails_on_mismatch(
    verifier, cleanup_registry, tmp_path, capsys
):
    registry_file = write_registry(
        tmp_path, [package("Alpha", "ALPHA"), package("Beta", "BETA")]
    )
    checker = checker_returning(
        cleanup_registry,
        Alpha=("present", "ALPHA", ""),
        Beta=("present", "WRONG", ""),
    )

    assert verifier.main(registry_file, checker) == 1

    output = capsys.readouterr().out
    assert "Checked 2 registry packages: 1 match, 1 mismatch" in output
    assert "[FAIL] Beta" in output


def test_main_passes_when_errors_are_only_network_failures(
    verifier, cleanup_registry, tmp_path, capsys
):
    registry_file = write_registry(
        tmp_path, [package("Alpha", "ALPHA"), package("Beta", "BETA")]
    )
    checker = checker_returning(
        cleanup_registry,
        Alpha=("present", "ALPHA", ""),
        Beta=("error", "", "timed out"),
    )

    assert verifier.main(registry_file, checker) == 0
    assert "Could not verify Beta" in capsys.readouterr().out


def test_token_is_only_sent_to_the_exact_forge_host(
    cleanup_registry, monkeypatch
):
    monkeypatch.setenv("GITHUB_TOKEN", "secret")
    monkeypatch.setenv("GITLAB_TOKEN", "secret")

    trusted = cleanup_registry.headers_for_url(
        "https://raw.githubusercontent.com/owner/repo/main/plugin.py"
    )
    lookalikes = [
        "https://raw.githubusercontent.com.evil.example/owner/repo/main/plugin.py",
        "https://evil.example/github.com/owner/repo/main/plugin.py",
        "https://gitlab.com.evil.example/owner/repo/-/raw/main/plugin.py",
    ]

    assert trusted["Authorization"] == "token secret"
    for url in lookalikes:
        headers = cleanup_registry.headers_for_url(url)
        assert "Authorization" not in headers
        assert "PRIVATE-TOKEN" not in headers
