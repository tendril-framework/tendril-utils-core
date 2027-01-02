Installation and upgrades
=========================

Use a Python 3.12 or newer virtual environment. To install a published
release and check which version is active, run

.. code-block:: console

   $ python -m pip install tendril-utils-core
   $ python -c "from importlib.metadata import version; print(version('tendril-utils-core'))"

For the revision described here, install from the root of a Git checkout
with history and tags. The build derives the version from Git.

.. code-block:: console

   $ python -m pip install .
   $ tendril-versions

The console command prints a JSON report to stdout. Diagnostics go to
stderr. An implicit default instance may be absent. An explicitly selected
instance must exist. The command also works with core alone.

.. _migration:

Upgrading from the 0.6 series
-----------------------------

* Replace imports of ``tendril.utils.pydantic`` with
  ``tendril.utils.pydantic_ext``. Use Pydantic 2.11 or later.
* Keep both ``tendril`` and ``tendril.utils`` implicit when distributing
  sibling modules. An initializer in either directory can hide other portions.
* Call ``log.init()`` at the application entry point before loading configuration.
  Library imports leave host handlers in place.
* If using ``tendril-config``, upgrade it together with core to a compatible
  revision supporting lazy startup. Give each setting a unique name and
  declare every plugin prerequisite. Restart after changing instance files.

To build the HTML guide, install the docs extra with
``python -m pip install ".[docs]"`` and run
``python -m sphinx -W -b html docs _build/html`` from the checkout.
