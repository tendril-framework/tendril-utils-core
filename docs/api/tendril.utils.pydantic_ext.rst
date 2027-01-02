Pydantic models and URLs
========================

Use TendrilTBaseModel for mappings and TendrilTORMModel for inputs with
attributes. Both accept field names. A Pydantic field or adapter validates
and normalises HTTP and HTTPS URLs. Direct StrHttpUrl construction skips
validation. Invalid inputs raise Pydantic ValidationError.

.. code-block:: python

   from pydantic import TypeAdapter
   from tendril.utils.pydantic_ext import StrHttpUrl

   url = TypeAdapter(StrHttpUrl).validate_python("https://example.org")
   assert isinstance(url, str) and url.endswith("/")

.. automodule:: tendril.utils.pydantic_ext
   :members: TendrilTBase, TendrilTBaseModel, TendrilTORMModel, StrHttpUrl
   :show-inheritance:
