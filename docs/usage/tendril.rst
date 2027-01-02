Application startup
===================

An application owns process logging. Select the instance before startup.
With a compatible installation of the separate ``tendril-config`` package
and a configured instance, use the following sequence in the entry point.

.. code-block:: python

   from tendril.utils import log

   log.init()
   from tendril import config

   config.init()
   logger = log.get_logger(__name__)
   logger.info("Configuration loaded")

Use ``log.init(console=sys.stderr)`` after importing ``sys`` if stdout
carries command output. Start workers after configuration succeeds.
Importing the manager alone is lazy. First public access also starts it.
Concurrent readers wait. A plugin must avoid waiting on another thread
that needs the manager during startup.

Instance selection
------------------

Set ``TENDRIL_INSTANCE_ROOT`` to choose a directory directly. Otherwise
``TENDRIL_INSTANCE_NAME`` defaults to ``tendril``. Search
``~/.NAME/tendril``, then ``/etc/NAME/tendril``. Only the default name
also searches ``~/.tendril``. A relative target in a ``redirect`` file
is resolved against its containing directory.

Use trusted sources. Instance files and expression defaults execute Python.
For example, for an option named ``WORKERS`` in the default instance,
``TENDRIL_WORKERS`` takes precedence over ``local_config_overrides.py``,
``instance_config.py``, mapped external data and the declared default.

Extending configuration
-----------------------

Place a direct plugin under ``tendril.config``. Include
``tendril.config.core`` in its dependencies when it uses instance settings.
See :doc:`../api/tendril.utils.config` for declarations, shared JSON data
and diagnostic controls. Startup runs once. A failed loader stops startup
and leaves earlier effects in place. Restart the process to retry.
