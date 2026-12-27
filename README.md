# PyPluginStore for Domoticz

PyPluginStore is a plugin store for [Domoticz](https://www.domoticz.com/) home automation. Browse, install, update, and remove Python plugins and frontend themes from a page inside the Domoticz web interface, instead of cloning repositories and installing dependencies by hand. It runs on Linux, including Raspberry Pi and Docker, and on Windows.

<img src="pypluginstore-social-preview.jpg" alt="PyPluginStore Banner" width="100%">

> This project is based on the original [ycahome/pp-manager](https://github.com/ycahome/pp-manager). Thanks to the original maintainers and contributors for their hard work.

## Key Features

- **One store page:** Search a public catalog of community plugins, see what is installed, and install, update, or remove with one click from the Domoticz **Custom** menu.
- **Verified releases:** Plugins that publish tagged releases are installed from a checksum-verified archive. Other plugins are installed from their Git branch.
- **Dependencies handled for you:** The `requirements.txt` of every installed plugin is installed into a separate folder, never into the system Python. This also works on systems that block `pip install` (PEP 668).
- **Updates your way:** Get a notification when updates exist, apply them automatically, or turn both off. Hold individual plugins back when you need to. A Release update keeps the previous version, so you can go back with **Revert**.
- **Themes:** Install, update, and remove Domoticz themes. Themes that ship JavaScript are marked with a **JS** badge, and built-in Domoticz themes cannot be removed.
- **Private plugins and forks:** Add your own repositories or track a different branch through the **Local registry** dialog.
- **Self-update:** PyPluginStore updates itself the same way it updates other plugins.

## Install and First Run

### Requirements

| Requirement | What to check |
| --- | --- |
| Domoticz | Python plugin support is enabled in the Domoticz about box. |
| Operating system | Linux, including Raspberry Pi, or Windows. |
| Python | PyPluginStore uses the Python 3 runtime that runs Domoticz. There is nothing extra to install. |
| Git | `git --version` works for the Domoticz service account. Git is used to install PyPluginStore, Git-based plugins, and themes. |
| Write access | The Domoticz service account can write to `domoticz/plugins`, `domoticz/www/templates`, `domoticz/www/styles`, and `domoticz/www/images`. |

Optional: when [`uv`](https://docs.astral.sh/uv/) is installed, PyPluginStore uses it to install plugin dependencies. Otherwise it uses `pip` from the Python that runs Domoticz.

### Installation

1. Open a shell on the Domoticz host and navigate to the Domoticz `plugins` folder.
   ```bash
   cd /path/to/domoticz/plugins
   ```

2. Clone PyPluginStore into the `plugins` folder.
   ```bash
   git clone https://github.com/adrighem/PyPluginStore.git
   ```

3. Restart Domoticz. In Docker, restart the container instead.
   ```bash
   sudo systemctl restart domoticz.service
   ```

4. In Domoticz, go to **Setup -> Hardware** and add a new hardware type of **PyPluginStore**. Ensure it is enabled.

5. Go to **Setup -> Users**, edit your user, and ensure the **Custom** menu is checked.

6. Open **Custom -> pypluginstore**. The plugin store should appear and immediately connect.

### Quick start: install your first plugin

1. Open **Custom -> pypluginstore**.
2. Type part of a name in the search box, for example `zigbee`.
3. Select **Install** on the plugin card. PyPluginStore downloads the plugin and installs its Python dependencies.
4. When the card shows `Installed: v...` with a **Git** or **Release** badge, restart Domoticz so it loads the new plugin. You can use the **Restart Domoticz** button in the store header (see [Restart button](#restart-button)).
5. Go to **Setup -> Hardware** and add the new plugin as hardware.

## Using the Dashboard

<a href="store-screenshot.png"><img src="store-screenshot.png" alt="PyPluginStore Dashboard" width="600"></a>

The header has three buttons: **Local registry**, **Refresh status** (check all installed items for updates now), and **Restart Domoticz**. Below it you can search, sort by name or last update, and show only installed items.

### 🧩 Plugins Tab

Each plugin card shows the supported platforms, author, repository and branch, and the last update date. An installed plugin also shows its channel (**Git** or **Release**), the installed version, and the available version.

| Button | What it does |
| --- | --- |
| **Install** | Downloads the plugin and installs its dependencies. |
| **Update** | Moves to the newest version on the current channel. If a Git update changes the plugin's Domoticz key, the store asks you to confirm first, because the existing hardware must then be added again. |
| **Switch to Stable** | Moves a Git installation to the plugin's verified Release. |
| **Revert to vX** | Goes back to the version that was installed before the last Release update. |
| **Remove** | Deletes the plugin folder. |

Restart Domoticz after an install, update, or revert so it loads the changed plugin.

### 🎨 Themes Tab

Theme cards list Domoticz themes. **Install** copies the theme into `domoticz/www/styles/`; after that, select the theme in the Domoticz settings. A yellow **JS** badge means the theme ships JavaScript that runs in your browser. Built-in themes such as `default` and `elemental` are marked **Built-in** and cannot be removed or replaced. A theme folder that PyPluginStore did not install is never overwritten.

### Settings on the Hardware Page

| Setting | Behavior |
| --- | --- |
| **Auto Update: All** | Checks installed plugins and PyPluginStore itself at startup and daily after 12:00, and applies eligible updates automatically. An update that changes a plugin's Domoticz key is not applied automatically; you get a notification instead. Themes are only updated from the Themes tab. |
| **Auto Update: All (NotifyOnly)** | The default. Runs the same checks but only sends a Domoticz notification when a newer version exists. |
| **Auto Update: None** | Applies no updates and sends no notifications. The store still refreshes its update status once a day. |
| **Debug** | Set to **True** for detailed Python logging. |
| **Git Ownership Repair** | Off by default. When Git refuses a plugin checkout with "detected dubious ownership", PyPluginStore first retries with a `safe.directory` exception. If that fails and this setting is **Enabled**, it changes the owner of that plugin folder to the Domoticz user (Linux only). |
| **Container Restart** | Set to **Enabled** only when Domoticz runs in a container with a restart policy. Lets PyPluginStore restart Domoticz by stopping it. See [Containers](#containers). |

## Advanced Operation

### Release and Git channels

A plugin is installed on one of two channels:

- **Release:** a checksum-verified archive of a tagged release. Used when the public catalog has a verified release for the plugin.
- **Git:** the newest commit of the configured branch. Used when no verified release exists, and always for local registry entries and for PyPluginStore itself.

An existing Git installation can move to Release with **Switch to Stable**. With **Auto Update: All** this happens automatically when the checkout is clean and the release is proven to continue from the installed commit. Once a plugin uses Release, a failed or unavailable release blocks the update; PyPluginStore does not silently fall back to Git.

See [Release and Git management](docs/release_management.md) for the full rules, confirmations, and recovery behavior.

### Local Registry Overrides

Use the local registry to add private plugins that are not in the public catalog, or to have this installation track a fork or a different branch.

Open **Local registry** in the Plugin Store header to add, edit, or delete entries. Local entries override public entries with the same ID, always use Git, and show a **Local** badge.

*See the [`registry_local.json` how-to](docs/registry_local.md) for the file format and examples.*

### Hold a plugin back from updates

To keep a plugin on the version you have, list it in `exceptions.txt` in the PyPluginStore folder, one package ID per line:

```bash
cd /path/to/domoticz/plugins/PyPluginStore
cp exceptions.orig exceptions.txt
echo "Zigbee2Mqtt" >> exceptions.txt
```

The package ID is the plugin's folder name on a new install and the **Plugin key** in the **Local registry** dialog. Select **Refresh status** after changing the file. A listed plugin shows an **Updates held** badge; manual and automatic updates and **Switch to Stable** skip it on both channels, while **Revert** stays available. Remove the line to update the plugin again.

### Shared dependencies

PyPluginStore installs the requirements of all installed plugins into one generated folder, `.shared_deps`, and makes it importable for every plugin. The first time, this needs one Domoticz restart, which PyPluginStore requests itself.

See [Shared dependencies](docs/shared_dependencies.md) for how it works and what to do when dependency installation fails.

### Restart button

The **Restart Domoticz** button asks the host OS to restart Domoticz. On Linux it needs a host service named `domoticz.service` and permission for the Domoticz user to restart it. On Windows it uses a one-shot scheduled task.

See [Restarting Domoticz](docs/restart.md) for the polkit, sudoers, and Windows setup.

### Containers

Inside a container, PyPluginStore can only restart Domoticz by stopping it, so the container needs a restart policy:

```yaml
services:
  domoticz:
    image: domoticz/domoticz:stable
    restart: unless-stopped
```

Then set **Container Restart** to **Enabled** on the PyPluginStore hardware page. See [Containers](docs/restart.md#containers) for details.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| **PyPluginStore hardware type is missing** | Restart Domoticz, confirm Python plugin support, and inspect the Domoticz log for plugin load errors. |
| **Custom -> pypluginstore is missing** | Enable the **Custom** menu for the current Domoticz user. Confirm `www/templates/pypluginstore.html` and `www/images/pypluginstore-icon.png` exist, check the Domoticz log for `Custom UI autoinstall failed`, then hard-refresh the browser. In Docker, inspect these paths inside the running container. |
| **The header is read-only** | Follow its recovery message. Usually this means restarting Domoticz, hard-refreshing a stale browser page, repairing web-folder access, or restoring the complete PyPluginStore folder. |
| **Git reports "dubious ownership"** | Correct the owner of the plugin folder, or enable **Git Ownership Repair** on the hardware page. |
| **Repo mismatch appears** | The installed checkout comes from a different repository than the catalog entry. For an intentional fork, create a matching [local override](docs/registry_local.md#repo-mismatch-warning). |
| **PyPluginStore self-update is refused** | Its own folder must be a clean Git checkout at the repository root, with an upstream and a fast-forward-only update path. Remove unintended tracked changes or local commits. Check the header and `self_update.log`. |
| **A plugin shows Unverified and Remove is disabled** | The folder matches only by name and its `plugin.py` does not confirm the plugin, for example a folder left with just `Data/` or `Conf/`. PyPluginStore will not delete it. Inspect the folder and remove it manually if it is not needed, then select **Refresh status**. |
| **Install is blocked because a folder already uses the package folder or Domoticz key** | Another folder already holds that package folder name or declares the same `<plugin key>` in `plugin.py`, and Domoticz cannot load two plugins with one key. Remove or rename that folder manually, then select **Refresh status**. |
| **Update says it changes the Domoticz plugin key** | The new version declares a different `<plugin key>` than the installed one. After the update and a restart, hardware that uses the plugin stops working and must be added again, usually with new settings. Read the plugin's own release notes, then select **Update** and confirm. Automatic updates skip such a version until you do. |
| **Theme install is refused** | The target folder in `domoticz/www/styles/` is a built-in theme or a folder PyPluginStore did not install. Remove or rename your own folder first. |
| **A Local registry error appears** | Correct `registry_local.json`, then reopen the **Local registry** dialog. Release management remains paused while the file is invalid. |
| **Dependency resolution fails** | Follow [Dependency failures](docs/shared_dependencies.md#dependency-failures) and inspect the Domoticz log. |
| **Header says other plugins can't import shared dependencies** | Follow [Shared dependencies](docs/shared_dependencies.md). In a container, see [Containers](docs/restart.md#containers). |
| **Restart times out** | Restart Domoticz externally, then check `restart_domoticz.log` in the PyPluginStore folder. On Windows, also inspect the `\PyPluginStore-Domoticz-Restart` Task Scheduler history. |
| **Logs show `�` characters** | The command printed bytes that are not valid UTF-8 or not valid in the system code page. PyPluginStore replaces them and judges success by the exit code, so the output is still usable. Check the return code on the line before. |

## Plugin authors and contributors

### Register a plugin

To list your plugin in the public catalog, open a pull request that adds one package record to `registry.json`. Follow [Register a plugin in CONTRIBUTING.md](CONTRIBUTING.md#register-a-plugin) for the checklist, the record format, and the delivery options.

### Contribute to PyPluginStore

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, registry and Release maintenance, and commit conventions.

## License

PyPluginStore is open-source software licensed under the GNU General Public License version 3, or (at your option) any later version. See the [LICENSE](LICENSE) file for the full text of the license.

## Support and project links

- [Domoticz forum discussion](https://forum.domoticz.com/viewtopic.php?t=44626) for usage questions and community help
- [GitHub Issues](https://github.com/adrighem/PyPluginStore/issues) for reproducible bugs and feature requests
- [Releases](https://github.com/adrighem/PyPluginStore/releases)
- [Changelog](CHANGELOG.md)
- [Contributing guide](CONTRIBUTING.md)
- [GNU GPL v3 or later license](LICENSE)
