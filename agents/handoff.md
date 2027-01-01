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
