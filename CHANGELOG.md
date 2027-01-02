# Changelog

## Unreleased

- Build the six-module guide with tendril-sphinx and verify installed packages in shared CI.
- Check tag, modules, namespaces and console entry point before a reviewed release.
- Complete inline annotations for configuration and callable execution.
- Return masked diagnostic strings and null directly without JSON probing.

- Preserve all settings in dictionary reports when groups share a heading.

- Check required plugin dependencies and loader signatures before startup.
- Reject duplicate settings, manager attribute collisions and runtime file reloads.

- Load external_configs.d without a base file and support required JSON files.
- Fall through missing paths while preserving explicit null. Map an empty path to the full document.
- Reuse JSON data within one load and support summarize=True for large settings.

- Resolve constants and options once per binding and retain the winning source.
- Redact masked defaults and short or structured values. Log override names only.

- Support lazy ConfigManager startup, explicit TENDRIL_INSTANCE_ROOT and strict named instance selection.
- Resolve relative redirects from the selected directory. Reject empty and missing targets.

- Application entry points must call log.init() to take over logging. Imports preserve host handlers.
- Apply named logging overrides to existing and third-party loggers. Keep tendril-versions diagnostics on stderr.

- Include implicit namespace children and resource roots. Add get_namespace_packages for effective import locations.
- Support replaceable version report settings, preserving programmatic registrations.
- Allow tendril-versions without a default instance. Diagnose malformed configuration plugins and remove the distutils import.

- Build with Hatchling and hatch-vcs for Python 3.12 and newer.
- Require Pydantic 2.11 or newer and tendril-utils-yaml 0.3.0 or newer.
- Remove six and wheel from runtime requirements.
- Use native namespace packages for tendril and tendril.utils.
- Preserve the ordered tableau20 list and annotate its normalised RGB triples.
- Support StrHttpUrl in plain Pydantic models and TypeAdapter.
- Move imports from `tendril.utils.pydantic` to `tendril.utils.pydantic_ext` to avoid shadowing Pydantic.
- Fix run_callable_async returning unawaited coroutines from callable objects and synchronous wrappers.
