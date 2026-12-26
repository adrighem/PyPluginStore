# Contributing to PyPluginStore

This guide is for plugin authors who want their plugin listed in the store, and
for people who work on PyPluginStore itself. For installing and using the
store, see the [README](README.md).

- [Register a plugin](#register-a-plugin)
- [Registry maintenance](#registry-maintenance) and [theme registry maintenance](#theme-registry-maintenance)
- [Release index maintenance](#release-index-maintenance)
- [Development setup](#development-setup)
- [Releases](#releases)

## Register a plugin

To add a plugin, open a pull request with one complete registry-v2 package
record and its certified Domoticz identity.

Before opening a pull request:

1. Keep `plugin.py` at the repository root and use a stable Domoticz plugin key.
2. Use a canonical, credential-free HTTPS repository URL and identify its branch.
3. Record Linux, Windows, both, or unknown platform support.
4. Add one complete registry-v2 package record to the `packages` array in `registry.json`. Choose a delivery option from [Plugin Delivery Options](#plugin-delivery-options).
5. Follow the schema, identity, and delivery-policy guidance in [Registry maintenance](#registry-maintenance).

CI validates the repository, root `plugin.py`, and exact Domoticz key. For a
package with `delivery.preferred` set to `"release"`, it validates the indexed
release archive instead. The weekly or manually triggered registry scan
(Sundays, `scan_plugins.yml`) refreshes repository metadata and accepted
Releases, then opens a separate pull request for review. Merging another
registry edit does not itself refresh repository timestamps.

## Plugin Delivery Options

Maintainers can submit plugins using one of two delivery channels. **Release-based delivery is the preferred and recommended option** for all registered plugins.

### 1. Release-Based Delivery (Preferred & Recommended)
Release-based delivery distributes your plugin via static, immutable release archives (source ZIPs or attached ZIP assets) tagged on your repository forge (GitHub, GitLab, Codeberg, etc.).

**Advantages:**
- **Stability:** Users receive tested, tagged versions rather than moving branch commits.
- **Security:** Downloads are checksum-verified (SHA-256) and anchored in the public release index.
- **Speed:** Only the target version archive is downloaded and extracted, bypassing full Git clones and repository history overhead.
- **Continuous Lifecycle:** New releases are automatically discovered, certified, and proposed via our weekly scanner.

**Example Configuration (`release_if_indexed`):**
```json
{
  "package_id": "ExampleReleasePlugin",
  "domoticz_key": "EX-RELEASE",
  "description": "Stable release-based plugin",
  "repository": {
    "url": "https://github.com/maintainer/domoticz-plugin",
    "branch": "main"
  },
  "platforms": ["linux"],
  "delivery": {
    "preferred": "release_if_indexed",
    "git_supported": true,
    "release": {
      "provider": "github",
      "channel": "stable",
      "tag_pattern": "^v?[0-9]+(?:\\.[0-9]+){1,3}$",
      "artifact": "source_zip",
      "source_path": ".",
      "mutable_paths": []
    }
  }
}
```

### 2. Git-Based Delivery (Alternative)
Git-based delivery clones the configured repository branch directly to the user's system.

**Use cases:**
- Initial development or beta-testing phases where tags are not yet established.
- Dynamic plugins that require tracking active branch commits directly.

**Example Configuration (`git` only):**
```json
{
  "package_id": "ExampleGitPlugin",
  "domoticz_key": "EX-GIT",
  "description": "Branch-based Git plugin",
  "repository": {
    "url": "https://github.com/maintainer/domoticz-git-plugin",
    "branch": "main"
  },
  "platforms": ["linux"],
  "delivery": {
    "preferred": "git",
    "git_supported": true
  }
}
```

## Registry maintenance

Public registry entries live in `registry.json`. Private plugins, local forks,
and test branches should use `registry_local.json`; see
[docs/registry_local.md](docs/registry_local.md).

The public document has `schema_version: 2` and a `packages` array. Package IDs
are explicit values, not JSON object keys:

```json
{
  "schema_version": 2,
  "packages": [
    {
      "package_id": "ExamplePlugin",
      "domoticz_key": "EXAMPLE",
      "description": "Example plugin for Domoticz",
      "repository": {
        "url": "https://github.com/example-owner/domoticz-example-plugin",
        "branch": "main"
      },
      "platforms": ["linux", "windows"],
      "delivery": {
        "preferred": "release_if_indexed",
        "git_supported": true,
        "release": {
          "provider": "github",
          "channel": "stable",
          "tag_pattern": "^v?[0-9]+(?:\\.[0-9]+){1,3}$",
          "artifact": "source_zip",
          "source_path": ".",
          "mutable_paths": []
        }
      }
    }
  ]
}
```

`package_id` is the stable PyPluginStore identity. `domoticz_key` is the exact
root `plugin.py` `<plugin key="...">` and may differ from it. PyPluginStore uses
`domoticz_key` to detect installed copies in any folder and to confirm a folder
before Remove deletes it, so it must match the plugin's real key. A Domoticz key
change is a compatibility change and needs explicit review. Repository identity
uses one canonical, credential-free HTTPS web URL; use an empty `platforms`
array when support is unknown.

When an upstream repository is renamed or transferred, update `repository.url`
and list the old identity in `repository.previous_identities`. Accepted
releases and installed copies recorded under a listed identity keep their
lineage; the next certified release moves to the new identity. For GitHub the
release scanner first checks that both names resolve to the same repository
ID. An identity change that is not listed still fails release generation.

Registry pull requests change `registry.json` only. Do not edit
`release_index.json` to rebind `registry_sha256`: after merge, the
`generate_plugin.yml` workflow rebinds it to the merged `registry.json` bytes
and raises `sequence` on `master`.

### Public Registry Field Reference (`registry.json`)

The public registry format supports the following fields within the `packages` array:

| Field | Type | Required | Explanation |
| --- | --- | --- | --- |
| `package_id` | String | Yes | Stable package identity; normal folder name for installation. |
| `domoticz_key` | String | Yes | Exact Domoticz `<plugin key="...">` value, mapping hardware configuration. |
| `description` | String | Yes | Description shown in the Plugin Store package catalog card. |
| `repository` | Object | Yes | Repository configuration containing `url` and `branch`. |
| `repository.url` | String | Yes | Canonical, credential-free HTTPS web URL to the source repository. |
| `repository.branch` | String | Yes | Active development or build branch to monitor. |
| `repository.previous_identities` | Array | No | Reviewed lowercase `host/owner/repository` identities this repository had before a forge rename (for example `github.com/owner/old-name`). Omit unless the repository was renamed. |
| `platforms` | Array | Yes | Target operating systems. Supported: `"linux"`, `"windows"`. Empty `[]` means unknown. |
| `requires_python` | String | No | Python version the plugin needs, as a version specifier such as `">=3.10"`. The store shows a Python badge when the Domoticz Python does not satisfy it. |
| `delivery` | Object | Yes | Delivery policy setting rules for updates and channels. |
| `delivery.preferred` | String | Yes | Preferred channel. One of: `"git"` (stay on Git branch), `"release"` (use release artifacts), `"release_if_indexed"` (use release if available, fallback to Git). |
| `delivery.git_supported` | Boolean | Yes | Explicitly denotes if Git branch-based installs are permitted. |
| `delivery.release` | Object | No | Release-specific policy configuration. Required if `preferred` is `"release"` or `"release_if_indexed"`. |
| `delivery.release.provider` | String | Yes | The forge host adapter. Must match the repository host: `"github"` for github.com, `"gitlab"` for gitlab.com, `"codeberg"` for codeberg.org. |
| `delivery.release.channel` | String | Yes | Channel restriction. Currently only `"stable"` is supported. |
| `delivery.release.tag_pattern` | String | Yes | Regex matching eligible stable tag names. The standard value is `^v?[0-9]+(?:\.[0-9]+){1,3}$`. |
| `delivery.release.artifact` | String | Yes | Archive to download. `"source_zip"` is the forge's source archive of the tag; `"asset_zip"` is a ZIP attached to the release. |
| `delivery.release.source_path` | String | Yes | Directory path within the extracted ZIP containing `plugin.py`. Use `"."` for the root. |
| `delivery.release.mutable_paths` | Array | Yes | Relative non-code file/folder paths that ship in the release but may be changed on the host (e.g. a packaged default config); the local version replaces the packaged one on update. Files the plugin creates itself (config, caches, tokens) are carried automatically and need no entry. Use `[]` when there are none. |
| `delivery.release.asset_name` | String | No | Exact filename of the attached ZIP asset. Only with the `"asset_zip"` artifact, which needs either this or `asset_pattern`, not both. |
| `delivery.release.asset_pattern` | String | No | Regex pattern matching the attached ZIP filename to select. Only with the `"asset_zip"` artifact. |
| `annotations` | Object | No | Optional object for extra metadata. Not used by entries in the public registry today. |

All delivery policies are explicit: CI rejects a `delivery.release` object that
leaves out `provider`, `channel`, `tag_pattern`, `artifact`, `source_path`, or
`mutable_paths`. GitHub, GitLab, and Codeberg packages normally use
`release_if_indexed`, a stable-tag source-archive policy, and
`git_supported: true`. A repository on any other host must stay Git-only
(`"preferred": "git"` and no `release` object); CI rejects release delivery for
it. See [Release and Git Management](docs/release_management.md).

The release adapters also contain Gitea, Forgejo, and generic HTTPS manifest
providers, with the fields `api_base`, `web_base`, `release_page_size`,
`allowed_origins`, and `manifest_url`. The public registry validator does not
accept those hosts yet, so do not use these fields in `registry.json`.

Do not add keyed package objects, positional arrays, `owner`/`repo` aliases, or
`plugin_key` to new public metadata. Those shapes exist only at explicit host
upgrade boundaries and are never emitted as schema v2.

To audit identities before a registry migration or broad metadata change:

```bash
python .github/scripts/certify_package_identities.py \
  --output /tmp/pypluginstore-package-identities.json
```

The certifier reads the selected root `plugin.py` and records its exact
Domoticz key and SHA-256. Missing or ambiguous keyed plugin tags block release
authorization.

Maintainers can infer and add platform metadata with:

```bash
GITHUB_TOKEN="$(gh auth token)" python .github/scripts/detect_plugin_platforms.py --missing-only
```

Maintainers can audit the public registry for entries whose configured branch no longer contains a root-level `plugin.py` with:

```bash
python .github/scripts/cleanup_registry.py
python .github/scripts/cleanup_registry.py --apply
```

The cleanup script supports GitHub, Codeberg, and GitLab entries. Dry-run is the
default; `--apply` removes missing entries from `registry.json`,
`update_times.json`, and `.github/platform_detection.json`.

## Theme registry maintenance

Theme registry entries live in `themes.json`. Use the following schema:

```json
{
  "my-theme": {
    "display_name": "My Theme",
    "author": "creator",
    "repository": "domoticz-my-theme",
    "branch": "dist",
    "description": "Clean, modern theme.",
    "target_dir": "my-theme",
    "source_path": ".",
    "entry_files": ["custom.css"],
    "contains_javascript": false,
    "requires_restart": "first_install"
  }
}
```

Private themes and local tests use `themes_local.json`.

### Theme Registry Field Reference (`themes.json`)

The theme registry format maps theme unique keys to objects with these fields:

| Field | Type | Required | Explanation |
| --- | --- | --- | --- |
| `display_name` | String | Yes | Friendly display name shown in the Theme catalog. |
| `author` | String | Yes | The GitHub user or organization that owns the theme repository. |
| `repository` | String | Yes | The name of the GitHub repository (e.g. `"domoticz-my-theme"`). Themes are cloned from `https://github.com/<author>/<repository>`. |
| `branch` | String | Yes | The branch to clone. |
| `description` | String | Yes | Brief description of the theme features and enhancements. |
| `target_dir` | String | Yes | Name of the install destination subdirectory in Domoticz `www/styles/`. A plain folder name: no slashes and no leading dot, and not the name of a built-in Domoticz theme such as `default` or `elemental`. |
| `source_path` | String | No | Subdirectory of the repository to install (defaults to `"."`). It must contain `custom.css`. The whole directory is copied, without `.git`. |
| `entry_files` | Array | No | List of stylesheet filenames (defaults to `["custom.css"]`). Informational: the installer does not use it to select files. |
| `contains_javascript` | Boolean | No | Set to `true` when the theme ships JavaScript (defaults to `false`). This flag puts the **JS** badge on the theme card. |
| `requires_restart` | String | No | Restart hint, typically `"first_install"` (the default). |

### Update Times Field Reference (`update_times.json`)

The `update_times.json` file is a schema-validated cache of last updated timestamps.

| Field | Type | Required | Explanation |
| --- | --- | --- | --- |
| `schema_version` | Integer | Yes | The tracking version. Must be `2`. |
| `updates` | Array | Yes | List of package update timestamp objects. |
| `updates[].package_id` | String | Yes | Stable package identifier. |
| `updates[].updated_at` | String | Yes | ISO 8601 UTC timestamp of the last observed update. |

Themes are compiled and served directly from `www/styles/` in Domoticz. To support different theme structures and compilation needs without complex schema additions, the registry uses two configuration parameters:
- `branch`: The checkout reference or build branch. Required in `themes.json`; `themes_local.json` falls back to `master` when it is left out.
- `source_path`: The directory in the checkout containing the installable files (defaults to `.`).

### Supported Developer Workflows

Theme authors are encouraged to choose the workflow that best fits their project's complexity:

1. **Minimal Hobbyist Workflow (Direct Clone)**
   - **Structure:** A single `custom.css` (and optional theme assets) committed directly to the root of the main branch.
   - **Metadata:** `branch` is set to the default branch (e.g. `main` or `master`), and `source_path` is `.`.

2. **Subfolder Compiler Workflow (Single Branch)**
   - **Structure:** The repository contains raw modular source code alongside compiled production assets. Production-ready files (including `custom.css`) are committed to a subfolder (e.g. `dist/`).
   - **Metadata:** `branch` is set to the default branch, and `source_path` is set to the output folder (e.g. `dist`). This prevents dev config files (like `package.json`, `.gitignore`, `webpack.config.js`) from being served directly under `www/styles/`.

3. **Clean Release Branch Workflow (Branch Split)**
   - **Structure:** The developer maintains a clean default branch for source files. A CI/CD workflow (like GitHub Actions) compiles, flattens, and publishes only the production-ready theme assets directly into the root of a dedicated build branch (e.g. `release` or `build`).
   - **Metadata:** `branch` is pointed to the build branch (e.g. `release`), and `source_path` is `.`. This is the most secure and performant option, keeping development files out of the repository checkout and avoiding sequential `@import` latencies for the end-user by shipping flattened CSS.

## Release index maintenance

Stable release discovery uses GitHub, GitLab, Codeberg/Forgejo, Gitea, and
generic HTTPS adapters that emit one provider-neutral `release_index.json`
bound to the exact `registry.json` bytes. The runtime uses the same provider
contracts for explicit status refreshes.

Release-index schema v2 likewise uses `releases` and `tombstones` arrays whose
records contain `package_id`; it does not serialize package IDs as object keys
or emit the legacy `plugin_key` identity field.

The weekly workflow checks every package whose explicit delivery policy is
release-eligible, including packages with no previously indexed release. A
maintainer can therefore publish releases after years of Git-only development:
the next successful scan can certify and propose the release without changing
`package_id` or editing the registry again.

Tombstoned releases remain blocked by release ID. A newer fully certified
release may reactivate the package only with an incremented revision and an
explicit `supersedes` link to the tombstone; that transition is reviewed in the
same weekly pull request.

Use report-only mode to inspect the same full scan without changing the index:

1. Inspect candidates without changing the tracked index. A cache avoids repeating provider and archive requests, and an output file keeps the provider-specific coverage and exclusion report for review:

```bash
python .github/scripts/generate_release_index.py \
  --report-only \
  --cache /tmp/pypluginstore-release-candidates.json \
  --report-output /tmp/pypluginstore-release-report.json
```

Review repository and Domoticz identities, tag policy, immutable source commit,
archive layout and hashes, mutable paths, migration evidence, predecessor
lineage, provider failures, and explicit no-release results. Then generate and
validate the exact registry/index pair:

```bash
python .github/scripts/generate_release_index.py \
  --update \
  --cache /tmp/pypluginstore-release-candidates.json
python .github/scripts/validate_plugins.py
```

Review the generated diff through a pull request. Weekly automation performs
the preview and generation, but does not publish runtime metadata without that
review and merge.

Commit-addressed source archives provide automatic Git-migration evidence. For
an attached ZIP, compare its canonical selected tree with the source archive at
the same commit; exact equivalence can authorize automatic migration. A
different or unverifiable asset remains manual. Generic manifest artifacts are
manual unless a stronger reviewed source-continuity contract authorizes them.

Do not hand forge API responses directly to the runtime or silently fall back
to Git after a release failure. A release-managed installation with unavailable
metadata remains blocked; a `release_if_indexed` package that has never
activated Release continues on Git. Existing compatibility/rollback safety
holds, notify-only mode, dirty or diverged checkouts, repository mismatches, and
insufficient migration evidence must all prevent automatic channel changes. New
intentional Git use for a public package requires a local registry override.

The public registry and release index are strict v2. Do not reintroduce a hybrid
document with legacy identity keys. Approved host-local legacy metadata remains
limited to explicit upgrade boundaries. Lagging installations retain their last
trusted metadata pair and update the manager through its independent Git
self-update path. PyPluginStore self-update stays Git-based and is intentionally
outside the release index.

## Development setup

The runtime has no third-party dependencies. The tests need only `pytest`:

```bash
python -m pip install pytest
python -m pytest -q
```

Many tests create Git repositories, so `git` must be installed. The frontend
smoke test needs Node.js and is skipped without it. CI runs the suite on Ubuntu and Windows with the current Python 3
release. Run it before submitting a code change.

## Generated plugin.py

`plugin.py` is generated from `plugin_core.py` plus the Domoticz XML header. If you edit `plugin_core.py`, run:

```bash
python .github/scripts/generate_plugin.py
```

Commit both `plugin_core.py` and the regenerated `plugin.py`. The generated file should use LF line endings; the repository `.gitattributes` file is configured to help keep this consistent.

### Decoding subprocess output

Domoticz may run its embedded Python with an ASCII locale, and Windows tools print in the console code page. Never rely on bare `text=True`:

- Output that is only logged or matched against messages (pip, restart and self-update commands, PowerShell, `schtasks`, mutating Git commands): pass `errors="replace"`, plus `encoding="utf-8"` when the tool emits UTF-8. A finished command must never be reported as failed because its output could not be decoded.
- Output parsed as file paths (`run_git_read_only`, for example `git ls-files -z`): capture bytes and call `.decode("utf-8")` yourself, so a decode error fails closed instead of producing a wrong path. Do not use `text=True` with strict decoding for this: on Windows the decode error happens in a reader thread, is swallowed, and leaves `stdout` as `None` with return code 0.
- Text files that users edit, such as `secpoluser.txt` and `exceptions.txt`: open with `encoding="utf-8"`.

## Releases

Release PRs are generated by release-please from Conventional Commit subjects on `master`.
Use `feat: ...` for features and `fix: ...` for user-facing fixes; plain subjects such as
`Install ...` are ignored and will not open a release PR.
