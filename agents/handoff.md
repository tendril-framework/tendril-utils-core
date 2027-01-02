# Package handoff

Add a dated entry per assignment. Include scope, changed contracts and import
paths, dependency changes, checks and results, migration risks, open questions
and suggested central updates for owner review. Never include credentials.

## 2027-01-01 — Namespace discovery and application version settings

Owner confirmed direct implicit children, all resource roots, manager-owned
contracts and standalone reporting. The patch replaces core-07-versions-review.
Reviewed core blobs a107071 (versions) and 6dfe958 (config). No new dependency.
The optional tendril-config plugin calls versions.apply_config during load.
Apply the companion patches against tendril-config 9c6bc18a after updating
core. The logging default fixes a pre-existing failure during startup.

The current manager is eager. Recheck INSTANCE_ROOT access, the default
InstanceNotFoundError and named instance handling during lazy migration.
Real configuration errors propagate. Use writable LOG_PATH in test instances.
Report the new plugin caller in the registry once a revision is available.
Central follow-up covers the expanded discovery contract and version options.

PYTHONPATH=src python -m pytest -q passed 55 on 3.12 and 3.13.
python -m build --no-isolation and a separate --wheel build used a synthetic
0.0.1 version. python -I -m pytest passed 55 on each installed 3.12 wheel
using preinstalled test dependencies. CLI checks covered no configuration
package, no default instance, configured JSON, malformed lists and missing
explicit instance. The companion integration test passed with current source
and legacy dependencies. Ruff and ty passed on versions.py and its tests.
python -m tox -e py could not provision pytest offline. Python 3.14/3.15,
the full quality gates, docs build and release checks remain pending.

## 2027-01-02 — Logging ownership

Owner confirmed every tendril-* script is an application. Call log.init()
once before configuration and worker startup. The first call selects the
console stream. The only core console entry point, tendril-versions, selects
stderr before optional configuration. Record versions.main as a caller of
log.init once the implementing revision is available.

Breaking change for applications relying on implicit startup. Audit each
entry point when its distribution enters scope. Imports no longer replace
handlers. An unqualified get_logger(name) inherits host levels before init.
Explicit levels still affect that named logger. apply_config defers until
startup. Preserve the original suppression list, human-readable console,
INFO file threshold and optional JSON file logging. Libraries installing
new handlers after startup may require separate integration.

Core-08 plus both configuration patches form the test baseline. Verify
installed wheels, CLI streams, reloads and both initialisation orders.

PYTHONPATH=src python -m pytest -q passed 58 on 3.12 and 3.13. Both
installed 3.12 wheels (direct and via sdist) passed 58 under python -I
with local dependencies. CLI matrix and companion integration passed.
Verified JSON file logging with a separate text console and JSON report.
Scoped Ruff and ty passed. Offline tox could not provision pytest. Python
3.14/3.15 and release checks remain pending.

## 2027-01-02 — Manager startup and instance selection

Core f9a3ec2b and tendril-config cc15c0dc. Direct managers stay eager by
default. The companion package passes lazy=True and exposes package metadata
for discovery. Public access or init() starts the process manager once.
A failed startup stays failed. No reload policy was introduced. The loading
thread can read resolved settings. Do not join threads reading the same
manager during startup. Explicit roots win. Only the default instance can
use ~/.tendril. Relative redirects resolve beside the redirect file.

Use the pair together. The companion removes its legacy module and direct
fsutils dependency. Set its minimum core version when a release is assigned.
Update the central record and confirm the companion caller after merge.
Review override logging, masked values and repeated parsing during options
work. Keep external mapping and dependency resolution work separate.

Source pytest on Python 3.12 and 3.13 passed 51 core and 16 config tests
per interpreter. With both restored core test files and the older duplicate
excluded, 70 passed on each. Python 3.12 direct and sdist-built wheels passed
67 tests per pair with preinstalled dependencies and a synthetic version.
Verified CLI fallback, invalid named instance and explicit root. Offline tox
could not provision pytest. Seven existing type errors in options and external
sources remain. The full release matrix and documentation build are pending.

## 2027-01-02 — Configuration values and diagnostics

Reviewed a6eec273 with tendril-config 5ca75b98. Owner retained trusted
Python expression defaults and partial visibility of long secrets. Defer
ConfigOptionConstruct until an actual consumer is introduced. Keep the
existing environment, local, instance, external and default precedence.
Constants and options cache results per context binding. A fresh binding
resets the cache. Configuration reload policy is still open.

Masked diagnostics hide expressions and show at most one eighth at each
end (cap eight). Short or structured secrets are redacted. None stays null.
Masked resolution failures raise ValueError without chained parser text.
Treat plugin logging, inline literals and derived values separately.
Apply the companion mail change after core. Update the central record when
merged. The lifecycle, logging and versions tests currently live in config.

Source pytest passed 58 core and 23 config tests on both 3.12 and 3.13.
New test modules passed Ruff and ty. Offline tox cannot provision pytest.
Two type diagnostics remain in external JSON and YAML source handling.
Direct and sdist-built wheel pairs each passed 81 tests on Python 3.12 with preinstalled dependencies.

## 2027-01-02 — Shared JSON configuration

Core eb45f554 and config 15399e7c. Owner confirmed external machine data
shared with LabVIEW, optional files by default, first present value including
null, and compact diagnostics. Kubernetes secrets remain separate and deferred.
The empty key path selects the root. A required file need not supply every
mapped key. Resolved files are shared within one source collection, so callers
must copy before mutating. Summaries do not serialise the original structure.
Update the central configuration record after merge. No new dependency.

Python 3.12 and 3.13 source pytest passed 56 core and 33 config tests each.
Direct and sdist-built wheel pairs each passed 89 tests on 3.12 with local
dependencies and synthetic versions. Both installed pairs passed a standalone
plugin probe with a directory-only manifest and 5,231 tags. Scoped ty passed
for config.py and the new tests. Ruff passed for the new tests. Offline tox
could not provision pytest. The remaining release matrix is pending.

## 2027-01-02 — One-time configuration plugin loading

Core 74002d40 with tendril-config 15399e7c. ConfigManager validates all
required plugin names and cycles before calling synchronous load(manager).
Declare ordering in depends. Move import-time work into load. Rename duplicate
settings and names that shadow manager attributes. A failure stops startup
without rollback or retry. Restart to read changed files. No second hook,
new import path, dependency or companion package change is required.

Source pytest passed 65 core and 33 config tests each on 3.12 and 3.13.
Both direct and sdist-built wheel pairs passed 98 tests each on 3.12 with
local dependencies and synthetic versions. A fresh application of both patches
passed 106 tests including eight restored external-source tests on 3.12.
Scoped ty passed for config and the new tests. Ruff passed for the new tests.
Offline tox could not provision test dependencies. Full CI remains pending.
Record the plugin contract in tendril-development after owner review.

## 2027-01-02 — Configuration reports and test ownership

Reviewed core 2e7b6303 with config 6906f87b. Six unit test files in config
run with core alone. Paired transfer patches preserve their contents and leave
instance, mail and version integration coverage in config. Source pytest with
the transfer passed 96 core and 10 config tests each on 3.12 and 3.13.
Both shared-heading tests failed before the report fix. With the fix and
original test locations, source pytest passed 108 tests on each version and
both wheel builds passed 108 on 3.12. Scoped ty and new-test Ruff passed.
Only grouped dictionary rendering changes. No added dependencies or caller
migration. Check CI and the config dependency floor before publication.

## 2027-01-02 — Core documentation, typing and release checks

Reviewed 701079619ddf1acc182026c7a1705f0469594f4a with tendril-config
b23c4590047c5df5a4a78e2f4ca650c0021f7cee. Confirmed the six test transfers
and repeated-heading fix. No new runtime requirements or moved symbols.
The callable overloads represent one level of awaiting. The existing executor
and loop ownership stay unchanged. Masked diagnostics bypass JSON probing.
The JSON compatibility check handles normal encoding exceptions and lets
unexpected failures surface. The source test originally swallowed a mock
assertion. It now verifies that the serializer was never called.

Baseline pytest passed 98 tests. In isolated local Git history, built v0.0.1
and a following development revision with python -m build --no-isolation.
Twine strict checks passed. tests/check_release.py accepted matching artifacts
and rejected a mismatched tag. Direct and sdist-built wheels each passed 100
tests via python -I -m pytest on 3.12 and 3.13. With locally supplied runtime
dependencies, uv pip check, fresh imports of all six modules, the installed
CLI without an instance and YAML coexistence after uninstall passed. Companion
pytest passed 10 tests on each interpreter. Ruff check, format --check and ty
passed. Sphinx -W built HTML, EPUB and PDF. Checked 13 Python examples.

Offline tox could not resolve dependencies. Check the shared workflow on
3.12–3.15 and verify the pypi environment and Trusted Publisher before tagging.
CI targets main. Rename the default branch before merge. Confirm the Read the Docs
build and update the portal link after subproject integration. The synthetic
tag is local test data only. No upstream tag or release was created.

## 2027-01-02 · Optional external manifests

The 0.7.1 candidate requires tendril-utils-yaml >=0.3.1. Publish YAML first.
Reviewed yml.load and test_composition.py at 3921ed091989036fb7d9dc596567b8046d919fb0.
The provider already owns discovery and composition. ConfigManager.load_config_files
now catches only YamlSourceNotFoundError. Direct ConfigExternalSources callers
remain strict. Migrate external_configs.yaml.d to external_configs.d.
Local wheel tests passed on 3.12–3.15, including the new cases in
tests/test_external_sources.py. Supply the accepted core revision to the
YAML caller registry and update the central dependency floor at release.
