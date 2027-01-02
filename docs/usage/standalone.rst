Using core in a library
=======================

Import only the utilities your library needs. This example validates a
URL and passes a normal string to downstream code. The host retains control
of logging and no configuration instance is required.

.. code-block:: python

   from tendril.utils import log
   from tendril.utils.pydantic_ext import StrHttpUrl, TendrilTBaseModel

   logger = log.get_logger(__name__)

   class Endpoint(TendrilTBaseModel):
       url: StrHttpUrl

   endpoint = Endpoint(url="https://example.org")
   assert endpoint.url == "https://example.org/"
   logger.debug("Validated endpoint")

Finding installed code
----------------------

Use import names to inspect a namespace and distribution names to query
packaging metadata. A single distribution can contribute several modules.

.. code-block:: python

   from tendril.utils import versions

   paths = versions.get_namespace_packages("tendril.utils")
   assert "tendril.utils.log" in paths
   roots = versions.get_namespace_package_locations("tendril.utils")
   assert roots
   print(versions.get_version("tendril-utils-core"))

For discovery rules and application registration see :doc:`../api/tendril.utils.versions`.
