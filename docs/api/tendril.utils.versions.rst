Namespace discovery and versions
================================

.. automodule:: tendril.utils.versions
    :members:
    :undoc-members:
    :show-inheritance:

Discovery and version reporting
-------------------------------

Use ``get_namespace_package_locations(name)`` for every resource root and
``get_namespace_packages(name)`` for the effective paths of direct children.
The latter maps each qualified name to a tuple of package directories or
one module file. Discovery imports the parent only. A directory with an
identifier name can be a namespace even when it contains only data.
Managers must validate their own plugin contracts.

Run ``tendril-versions`` to report installed distributions. With the matching
``tendril.config.versions`` plugin, an instance can set e.g.::

    VERSION_PREFIXES = ["drsti"]
    VERSION_PACKAGES = ["numpy", "opencv-python"]

The options accept lists of non-empty strings and default to empty lists.
Prefixes match distribution names literally. A prefix group takes precedence
over an individual distribution with the same key. Reapplying configuration
replaces both lists together. Explicit registrations and the default
``tendril`` prefix persist for the process. A missing default instance is
optional. Errors in installed plugins or explicitly requested instances
propagate. The normal application logging configuration also runs.

Logging ownership
-----------------

Like every Tendril application, this command calls ``log.init()`` at startup.
It selects stderr for its console even without an instance. Configuration
retains this choice when replacing the bootstrap handlers. Library callers
can use ``versions()`` without initialising application logging.
