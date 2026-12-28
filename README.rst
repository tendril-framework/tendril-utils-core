Tendril core utilities
======================

``tendril-utils-core`` provides configuration and logging infrastructure,
distribution and namespace discovery, synchronous and asynchronous execution
helpers, Pydantic model types and a colour palette.

The distribution contributes modules under ``tendril.utils`` and installs
the ``tendril-versions`` command. It shares that namespace with other packages.

Development
-----------

Use Python 3.12 or newer with tox and tox-uv. Run ``python -m tox -e py``
to test the installed wheel. See AGENTS.md for the review process.

Chintalagiri Shashank. Distributed under AGPL-3.0-or-later.
The palette module retains its own MIT notice.
