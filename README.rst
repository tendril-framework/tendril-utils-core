Tendril core utilities
======================

``tendril-utils-core`` provides configuration and logging infrastructure,
distribution and namespace discovery, synchronous and asynchronous execution
helpers, Pydantic model types and a colour palette.

The distribution contributes modules under ``tendril.utils`` and installs
the ``tendril-versions`` command. It shares that namespace with other packages.

Installation
------------

Use Python 3.12 or newer. Run ``python -m pip install .`` from a Git checkout
with tags to install this revision. The published package is available as
``tendril-utils-core``. See ``docs/installation.rst`` for upgrade instructions.

Using the utilities
-------------------

These examples target this source revision and Python 3.12+. Import just the
module you need. None of these examples requires a configured instance.

**Logging.** Libraries acquire a standard logger without taking over the host::

    from tendril.utils import log

    logger = log.get_logger(__name__)

Every Tendril application, including each ``tendril-*`` command, calls
``log.init()`` once before configuration and worker startup. This replaces
existing handlers. Use ``log.init(console=sys.stderr)`` when stdout carries
a report. The first call selects the stream. Per-logger configuration can
override suppression defaults. JSON file logging remains optional.

**Discovery.** Choose the result that matches the job::

    from tendril.utils import versions

    roots = versions.get_namespace_package_locations("tendril.utils")
    names = list(versions.get_namespace_package_names("tendril.utils"))
    paths = versions.get_namespace_packages("tendril.utils")

``roots`` includes resource-only directories. ``names`` contains direct
qualified children, including implicit namespaces. ``paths`` maps each
resolvable name to a tuple of effective package directories or one module
file. Discovery imports the parent. Validate plugin contracts separately.

**Installed versions.** Use distribution names here. Registration lasts for
the process. Use ``get_version(name)`` for a single lookup without registration::

    from tendril.utils import versions

    versions.register_package("pydantic")
    report = versions.versions()
    assert report["pydantic"] == versions.get_version("pydantic")

**Callbacks.** Pass a callable and its arguments. In async code use
``await run_callable_async(fn, *args, **kwargs)``. A synchronous caller
can reuse one loop for several calls::

    from tendril.utils.asyncif import AsyncLoopContext, run_callable_blocking

    async def double(n):
        return n * 2

    with AsyncLoopContext():
        assert run_callable_blocking(double, 3) == 6

The blocking helper stalls its caller. Avoid it in event-loop code.
Exit closes the context's loop. Keep loop-bound resources on their own loop.

**Models.** Use ``TendrilTORMModel`` for attribute access. Direct
``StrHttpUrl(value)`` skips validation. Use a model field or a Pydantic adapter::

    from tendril.utils.pydantic_ext import StrHttpUrl, TendrilTBaseModel

    class Endpoint(TendrilTBaseModel):
        url: StrHttpUrl

    assert Endpoint(url="https://example.org").url == "https://example.org/"

**Colours.** Import ``tableau20`` from ``tendril.utils.colors`` for 20 ordered
RGB triples in the range 0 to 1. Copy the list before editing it.

**Configuration.** The core supplies ``ConfigManager``, ``ConfigConstant``
and ``ConfigOption`` in ``tendril.utils.config``. Plugins list required
module names in ``depends`` and implement synchronous ``load(manager)``.
Missing dependencies, cycles and duplicate settings stop startup. Restart
the process to change configuration. The separate ``tendril-config`` package
provides ``from tendril import config``. With the matching lazy manager,
call ``config.init()`` at startup or access a setting to initialise once.
Initialise application logging first. Direct construction of ConfigManager
remains eager unless the caller passes ``lazy=True``.

Development
-----------

Use Python 3.12 or newer with tox and tox-uv. Run ``python -m tox -e py``
to test the installed wheel. Run ``python -m tox -e lint,types,docs`` for
static checks and the HTML guide. See CONTRIBUTING.md for release checks.

Chintalagiri Shashank. Distributed under AGPL-3.0-or-later.
The palette module retains its own MIT notice.
