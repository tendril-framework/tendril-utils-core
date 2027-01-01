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
