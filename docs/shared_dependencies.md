# Shared dependencies

Many Domoticz plugins need extra Python packages, listed in a
`requirements.txt` in the plugin folder. PyPluginStore installs these for you
into one generated folder, `.shared_deps`, inside the PyPluginStore folder.
Nothing is installed into the Python environment that Domoticz runs with, so
this also works on systems that block `pip install` (PEP 668).

## How plugins find the packages

Domoticz runs every plugin in its own Python interpreter, so a plugin can only
import packages that are on its own `sys.path`. PyPluginStore installs plugin
requirements into `.shared_deps` and writes one file,
`pypluginstore-shared-deps-<id>.pth`, into a site directory of the Python that
Domoticz runs with (`<id>` identifies the PyPluginStore folder, so several
Domoticz installs never overwrite each other's file):

- in a virtual environment (such as `/opt/venv` in the Docker image), its
  `site-packages`;
- otherwise the user site of the Domoticz user (for example
  `~/.local/lib/python3.13/site-packages`), then the system site directories.

Python reads that file whenever Domoticz creates a plugin interpreter, so every
plugin can import from `.shared_deps` without code changes. The file only acts
inside Domoticz: it puts `.shared_deps` ahead of site-packages there, so plugins
get the versions PyPluginStore resolved, and other Python programs using the
same site directory are not affected. To remove it, delete
`pypluginstore-shared-deps-*.pth` from that site directory.

## The one-time restart

Python only reads `.pth` files when an interpreter starts. At startup,
PyPluginStore checks whether the current Domoticz boot already saw the file. If
not, it writes the file and requests one Domoticz restart. If plugins still
cannot see the dependencies after that restart, PyPluginStore shows an error in
the header and does not restart again. When the restart request does not take
effect, restart Domoticz manually and check `restart_domoticz.log` in the
PyPluginStore folder. See [Restarting Domoticz](restart.md) for the permissions
the restart needs, and [Containers](restart.md#containers) when Domoticz runs
in Docker, Podman, or Kubernetes.

## How packages are installed

PyPluginStore treats `.shared_deps` as a generated environment, not a folder for
manual package installation. It resolves the `requirements.txt` files of all
installed plugins together and swaps in a complete, recoverable generation.

The installer is chosen once per run:

- `uv`, when it is found in `/usr/local/bin` or the system default executable
  path. A `uv` installed elsewhere, for example in `~/.local/bin`, is not used.
- otherwise `python -m pip` of the Python interpreter that runs Domoticz.

When `uv` is found and fails, PyPluginStore does not retry with `pip`.

Dependency installation can execute third-party Python build backends. The
generated folder isolates package files from the global environment, but it is
not an execution sandbox.

## Dependency failures

If dependency installation fails:

1. Check the Domoticz log for the plugin and requirement that caused the combined resolution failure.
2. Verify that `uv` is in `/usr/local/bin` or the system default path, or that the Python interpreter running Domoticz supports `python -m pip`.
3. Resolve incompatible requirement pins or host-specific build prerequisites, then retry the plugin operation.

Do not run `pip --target` directly into `.shared_deps`. A later generation swap can replace those files, and manual changes are not represented in the environment manifest.
