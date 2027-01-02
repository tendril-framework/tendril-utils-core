# Changelog

## Unreleased

## 0.7.1

- Delegate external manifest discovery to tendril-utils-yaml 0.3.1 or newer.
  Empty nested fragment directories no longer break startup. Rename
  `external_configs.yaml.d` to `external_configs.d` even without a base file.
  YAML now reports this obsolete layout consistently.

## 0.7.0 — 2027-01-02

### Upgrading

- Use Python 3.12 or newer, Pydantic 2.11 or newer and tendril-utils-yaml 0.3.0 or newer.
- Change imports from `tendril.utils.pydantic` to `tendril.utils.pydantic_ext`. The old module name has no alias.
- Call `log.init()` in application entry points before loading configuration or starting workers. Library imports preserve host logging handlers.
- Keep `tendril` and `tendril.utils` as implicit namespaces in sibling distributions.
- Use a matching lazy `tendril-config` revision for application startup. Declare every plugin dependency and give each setting a unique name. Restart to read changed configuration.

### Configuration

- Support lazy initialisation while keeping direct manager construction eager by default. Honour `TENDRIL_INSTANCE_ROOT`, reject missing named instances and resolve relative redirects from the selected directory.
- Validate synchronous loaders and their dependency graph before calling plugins. Missing or excluded dependencies, cycles, duplicate settings and manager attribute collisions stop startup. Failed startup is terminal.
- Resolve expressions and parse options once per binding. Preserve the winning source and merge repeated headings in diagnostic reports.
- Load ordered JSON mappings from `external_configs.yaml` and `external_configs.d`, including directory-only configurations. Support required files and whole-document mappings. Missing paths fall through and explicit null wins.
- Reuse each JSON document within a load. Use `summarize=True` for large settings. Masking takes precedence, hides defaults, redacts short or structured values and retains limited visibility for long strings.

### Logging, discovery and utilities

- Apply per-logger overrides to Tendril and third-party loggers. Keep `tendril-versions` diagnostics on stderr and its JSON report on stdout.
- Run `tendril-versions` without a default instance. Support configured packages and prefixes alongside explicit registrations.
- Include implicit namespace children and all resource roots. Use `get_namespace_packages()` for effective import locations.
- Await results returned by callable objects and synchronous wrappers in `run_callable_async()`.
- Validate `StrHttpUrl` through Pydantic models and `TypeAdapter`. Preserve the ordered `tableau20` palette.

### Packaging and documentation

- Build wheels and source distributions with Hatchling and hatch-vcs. Remove the distutils import and runtime requirements on six and wheel.
- Add inline annotations, shared CI, release artifact checks and a reviewed publishing workflow.
- Publish the six-module guide under the Tendril documentation portal. Fetch Git history and tags during documentation builds for consistent version reporting.
