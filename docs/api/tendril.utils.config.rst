
.. automodule:: tendril.utils.config
    :members:
    :undoc-members:
    :show-inheritance:

Resolving and displaying settings
---------------------------------

Declare dependencies first. Defaults are trusted Python expressions with
access to previously loaded values. For example::

    manager.load_elements([
        ConfigConstant("ROOT", repr("/srv/demo"), "Application directory"),
        ConfigOption("CACHE", "os.path.join(ROOT, 'cache')", "Cache directory"),
        ConfigOption("TOKEN", "None", "API credential", masked=True),
    ], doc="Application")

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
