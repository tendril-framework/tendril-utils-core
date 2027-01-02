# Core utilities

Review the assigned module and its tests. The six modules share the
`tendril.utils` namespace with other distributions. The console entry point
is `tendril-versions`. Keep package imports independent of application startup.
Discuss runtime changes with the owner before integrating them.

Use `python -m tox -e py` to test the installed wheel. During migration
also probe imports in a clean consumer environment. Report remaining failures
in the full lint, typing and documentation checks before release.

For usage, start with README.rst. The compact cross-package contract is in
../tendril-development/context/packages/tendril-utils-core.yaml. Check its
reviewed_revision. Use agents/interfaces.yaml for known callers.
