Application logging
===================

.. module:: tendril.utils.log

Libraries use ``get_logger(__name__)``. The application calls ``init()``
once to route root and third-party logging through the same sinks.
Existing handlers are replaced. The first call selects the console stream.
Use ``LOG_LOGGER_LEVELS`` in instance configuration to adjust noisy loggers,
for example ``{"urllib3": "WARNING"}``. Use ``set_logger_level`` for
a temporary debugging session. JSON_LOGS applies to files. Console output
keeps the configured human-readable format.

.. autofunction:: get_logger

.. autofunction:: init

.. autofunction:: apply_config

.. autofunction:: known_loggers

.. autofunction:: set_logger_level
