"""exceptions.txt holds listed plugins back on every update path."""

from plugin_core_helpers import configure_home, write_plugin_py


class FakeGitResult:
    def __init__(self, stdout="", stderr="", returncode=0):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


def _installed_plugin(plugin_core_module, tmp_path, monkeypatch, exclusions):
    plugins_dir, manager_dir = configure_home(plugin_core_module, tmp_path)
    plugin_dir = plugins_dir / "Domoticz-Example"
    (plugin_dir / ".git").mkdir(parents=True)
    write_plugin_py(plugin_dir, key="EXAMPLE", name="Example")
    if exclusions is not None:
        (manager_dir / "exceptions.txt").write_text(exclusions, encoding="utf-8")
    plugin = plugin_core_module.BasePlugin()
    plugin.plugin_data = {
        "Example": ["owner", "Domoticz-Example", "Example description", "master", ""],
        "Other": ["owner", "Domoticz-Other", "Other description", "master", ""],
    }
    plugin.load_exception_list()
    git_calls = []

    def fake_run(command, cwd=None, **kwargs):
        git_calls.append(command)
        if command[-2:] == ["remote", "-v"]:
            return FakeGitResult(
                stdout="origin\tgit@github.com:owner/Domoticz-Example.git (fetch)\n"
            )
        return FakeGitResult()

    monkeypatch.setattr(plugin_core_module.subprocess, "run", fake_run)
    responses = []
    monkeypatch.setattr(plugin, "sendApiResponse", responses.append)
    return plugin, git_calls, responses


def test_exception_file_skips_comments_and_blank_lines(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, _, _ = _installed_plugin(
        plugin_core_module,
        tmp_path,
        monkeypatch,
        "# comment\n\n  Example  \n#Other\n",
    )

    assert plugin.exception_list == ["Example"]


def test_exclusion_matches_package_id_without_regard_to_case(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, _, _ = _installed_plugin(
        plugin_core_module, tmp_path, monkeypatch, "example\n"
    )

    assert plugin.is_update_excluded(plugin.get_registry_entry("Example")) is True
    assert plugin.is_update_excluded(plugin.get_registry_entry("Other")) is False
    assert plugin.excluded_update_keys() == ["Example"]


def test_exclusion_still_matches_legacy_description_line(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, _, _ = _installed_plugin(
        plugin_core_module, tmp_path, monkeypatch, "Example description\n"
    )

    assert plugin.is_update_excluded(plugin.get_registry_entry("Example")) is True
    assert plugin.is_update_excluded(plugin.get_registry_entry("Other")) is False


def test_no_exception_file_excludes_nothing(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, _, _ = _installed_plugin(plugin_core_module, tmp_path, monkeypatch, None)

    assert plugin.exception_list == []
    assert plugin.excluded_update_keys() == []


def test_excluded_plugin_is_skipped_before_any_channel_is_chosen(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, git_calls, _ = _installed_plugin(
        plugin_core_module, tmp_path, monkeypatch, "Example\n"
    )
    coordinator = plugin.install_update_strategy

    def fail_decision(*args, **kwargs):
        raise AssertionError("an excluded plugin must not reach channel selection")

    monkeypatch.setattr(coordinator, "_runtime_decision", fail_decision)
    git_calls.clear()

    for trigger in ("manual", "automatic"):
        assert coordinator.update(
            plugin.get_registry_entry("Example"), trigger=trigger
        ) == (True, "Excluded by exception list")
    assert coordinator.check_for_update(
        plugin.get_registry_entry("Example"), trigger="automatic"
    ) is None

    assert plugin.update_status["Example"] == "unknown"
    assert git_calls == []


def test_update_command_reports_exclusion(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, git_calls, responses = _installed_plugin(
        plugin_core_module, tmp_path, monkeypatch, "Example\n"
    )
    git_calls.clear()

    plugin.handleApiCommand({"action": "update", "plugin_key": "Example"})

    assert responses[0]["status"] == "error"
    assert responses[0]["plugin_key"] == "Example"
    assert "exceptions.txt" in responses[0]["message"]
    assert git_calls == []


def test_use_release_command_reports_exclusion_but_rollback_is_not_blocked(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, _, responses = _installed_plugin(
        plugin_core_module, tmp_path, monkeypatch, "Example\n"
    )
    executed = []
    monkeypatch.setattr(
        plugin,
        "executeReleaseManagementAction",
        lambda **kwargs: executed.append(kwargs["action"]) or {"status": "success"},
    )

    plugin.handleApiCommand({"action": "use_release", "plugin_key": "Example"})
    plugin.handleApiCommand({"action": "rollback", "plugin_key": "Example"})

    assert responses[0]["status"] == "error"
    assert "exceptions.txt" in responses[0]["message"]
    assert executed == ["rollback"]


def test_list_plugins_reports_update_exclusions(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, _, responses = _installed_plugin(
        plugin_core_module, tmp_path, monkeypatch, "Example\n"
    )

    plugin.handleApiCommand({"action": "list_plugins"})

    assert responses[0]["update_exclusions"] == ["Example"]


def test_exclusion_log_names_the_real_file(
    plugin_core_module, tmp_path, monkeypatch
):
    plugin, _, _ = _installed_plugin(
        plugin_core_module, tmp_path, monkeypatch, "Example\n"
    )
    logged = []
    monkeypatch.setattr(plugin_core_module.Domoticz, "Log", logged.append)

    plugin.log_update_exclusion("Example")

    assert logged == [
        "Plugin Example is excluded from updates by exceptions.txt. Skipping."
    ]
