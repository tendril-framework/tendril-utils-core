Configuration
=============

.. module:: tendril.utils.config


Configuration plugins
---------------------

Each direct plugin declares its required modules by fully qualified name.
Use ``depends = []`` for a plugin with no prerequisites. For example::

    from tendril.utils.config import ConfigOption

    depends = ["tendril.config.core"]

    def load(manager):
        manager.load_elements([
            ConfigOption("WORKERS", "4", "Worker count", parser=int),
        ], doc="Workers")

Keep module imports free of startup actions. The manager imports plugins and
checks dependencies before calling any loader. Missing or excluded requirements
and cycles stop startup. Each synchronous loader runs once after its dependencies.
Declare any order you rely on. Each setting name must be unique across all
groups and plugins and must leave manager attributes intact.

A loader exception stops startup. Earlier effects remain in place and later
calls to ``init()`` re-raise the failure. Restart the application to retry or
read changed configuration files.

Resolving and displaying settings
---------------------------------

Declare dependencies first. Defaults are trusted Python expressions with
access to previously loaded values. For example::

    manager.load_elements([
        ConfigConstant("ROOT", repr("/srv/demo"), "Application directory"),
        ConfigOption("CACHE", "os.path.join(ROOT, 'cache')", "Cache directory"),
        ConfigOption("TOKEN", "None", "API credential", masked=True),
    ], doc="Application")

Groups with the same heading, including the empty heading, share one section
in doc_render() and json_render(). Each setting name must still be unique.

Constants ignore overrides. Options prefer environment, local, instance,
external and finally default values, in that order. Overrides are data.
A parser receives the selected value once. Rebinding starts a new resolution.
The manager and rendered reports use the same resolved value and source.

With ``masked=True``, reports hide the default expression. Strings expose
one eighth of their characters at each end, rounded down and capped at eight.
Shorter than eight characters, or non-string values, show ``[redacted]``.
An unset ``None`` stays null. Application code still receives the full value.
Mask derived settings separately if their values also contain secrets.
Keep documentation strings and parser logging free of credentials.

Shared JSON documents
---------------------

A machine definition maintained outside Tendril can supply several options.
Declare a list in ``external_configs.yaml`` or use list fragments under
``external_configs.d/``. The base list comes first, then fragments in filename
order. The YAML loader requires trusted inputs.

The manager delegates discovery to ``tendril-utils-yaml``. If no input is
found, including in an empty directory tree, ``EXTERNAL_CONFIG`` stays
``None``. Direct construction of ``ConfigExternalSources`` remains strict.
A present manifest must yield a list. An obsolete ``external_configs.yaml.d``
directory, a malformed document or a failed read stops startup.

.. code-block:: yaml

    - format: json
      path: /srv/machines/line1.json
      required: true
      keymap:
        MACHINE_TAGS: plc:tags
        MACHINE_DEFINITION: ""
    - format: json
      path: /srv/machines/defaults.json
      keymap:
        MACHINE_TAGS: tags

Use an empty quoted string for the entire document. A colon separates object
keys. A list can be returned as a value. Each option uses the first complete
path. An absent key or a non-object intermediate allows the next mapping.
An explicit JSON null, false, zero or empty collection ends the search.
When all paths miss, the option falls back to its declared default.

The default for ``required`` is false. A missing required file raises
``ExternalConfigMissingError`` at startup even if its options have overrides.
Invalid JSON, permission errors and invalid declarations propagate for
optional files too. Environment variables in paths are expanded. Relative
paths retain the process working directory as their base.

Each resolved file is read once per source collection. Mappings can share
the same mutable objects. Treat them as read-only or copy before editing.

.. code-block:: python

    manager.load_elements([
        ConfigOption("MACHINE_TAGS", "{}", "PLC tags", summarize=True),
        ConfigOption("MACHINE_DEFINITION", "None", "Machine data", summarize=True),
    ], doc="Machine")

The application receives the full objects. Diagnostics replace the default
expression and show counts such as ``<dict: 5231 entries>`` for dictionaries,
item counts for lists and tuples, and lengths for strings. Scalars remain
unchanged. Masking takes precedence over summarisation.

Manager and declarations
------------------------

.. autoclass:: ConfigManager
   :members: init, load_elements, instance_path, doc_render, json_render, log_render
   :undoc-members:

.. autoclass:: ConfigConstant

.. autoclass:: ConfigOption

.. autofunction:: bool_parser

.. autoclass:: ConfigExternalSources
   :members: get

.. autoclass:: ConfigExternalJSONSource

.. autoexception:: InstanceNotFoundError

.. autoexception:: ExternalConfigMissingError

.. autoexception:: ExternalConfigFormatError

.. autoexception:: ExternalConfigKeyError
