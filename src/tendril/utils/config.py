#!/usr/bin/env python
# encoding: utf-8

# Copyright (C) 2018 Chintalagiri Shashank
#
# This file is part of tendril.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""
Config Infrastructure Module (:mod:`tendril.utils.config`)
==========================================================

This module provides reusable infrastructure used by the tendril instance
configuration.

TODO Describe Architecture and Usage somewhere

"""

import os
import json
import importlib
import inspect
import logging
from collections.abc import Callable, Iterable, Mapping
from functools import cached_property
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from runpy import run_path
from threading import RLock, get_ident
from typing import Any
from tendril.utils.versions import get_namespace_package_names
from tendril.utils.files import yml

logger = logging.getLogger(__name__)


def is_jsonable(x):
    try:
        json.dumps(x)
        return True
    except:
        return False


class ConfigElement(object):
    def __init__(
        self, name, default, doc, parser=None, masked=False, *, summarize: bool = False
    ):
        self.name = name
        self.default = default
        self.doc = doc
        self.parser = parser
        self.masked = masked
        self.summarize = summarize
        self.source: str | None = None
        self._ctx: dict[str, Any] = {}

    @property
    def ctx(self) -> dict[str, Any]:
        return self._ctx

    @ctx.setter
    def ctx(self, context: dict[str, Any]) -> None:
        # Declarations may be reused. A new binding starts a new resolution.
        self._ctx = context
        self.source = None
        self.__dict__.pop("raw_value", None)
        self.__dict__.pop("value", None)

    def doc_render(self) -> list[Any]:
        default = self.default
        if self.masked:
            default = "[redacted]"
        elif self.summarize:
            default = "[summarized]"
        return [self.name, self.doc, default, self.jsonable_value, self.source]

    @property
    def value(self) -> Any:
        raise NotImplementedError

    @property
    def masked_value(self) -> Any:
        """Show at most one eighth at each end, capped at eight characters."""
        value = self.value
        if not self.masked or value is None:
            return value
        if not isinstance(value, str) or len(value) < 8:
            return "[redacted]"
        width = min(len(value) // 8, 8)
        return f"{value[:width]}...{value[-width:]}"

    @property
    def jsonable_value(self) -> Any:
        value = self.masked_value
        if self.summarize and not self.masked:
            if isinstance(value, dict):
                return f"<dict: {len(value)} entries>"
            if isinstance(value, (list, tuple)):
                return f"<{type(value).__name__}: {len(value)} items>"
            if isinstance(value, str):
                return f"<str: {len(value)} characters>"
        return value if is_jsonable(value) else str(value)


def bool_parser(value):
    if not value:
        return False
    if isinstance(value, str):
        if value.lower() in {"y", "yes", "t", "true", "on", "1"}:
            return True
        if value.lower() in {"n", "no", "f", "false", "off", "0"}:
            return False
        raise ValueError(f"invalid truth value {value!r}")
    else:
        return bool(value)


class ConfigConstant(ConfigElement):
    """
    A configuration `constant`. This is fully specified in the core
    configuration module and cannot be changed by the user or the instance
    administrator without modifying the code.

    The value itself is constructed using ``eval()``.
    """
    @cached_property
    def value(self) -> Any:
        self.source = "hardcoded"
        return eval(self.default, self.ctx)


class ConfigOption(ConfigElement):
    """
    A configuration `option`. These options can be overridden
    by specifying them in the ``instance_config`` and
    ``local_config_overrides`` files.

    If specified in one of those files, the value should be
    the actual configuration value and not an expression. The
    default value specified here is used through ``eval()``.

    """
    @cached_property
    def raw_value(self) -> Any:
        """Resolve by key presence. Explicit false, zero and None are values."""
        for key, source in (
            ("_environment_overrides", "environment_override"),
            ("_local_config", "local_override"),
            ("_instance_config", "instance_config"),
        ):
            mapping = self.ctx.get(key)
            if mapping is not None and self.name in mapping:
                self.source = source
                return mapping[self.name]

        external = self.ctx.get("_external_configs")
        if external is not None:
            try:
                value = external.get(self.name)
            except ExternalConfigKeyError:
                pass
            else:
                self.source = "external_config"
                return value

        self.source = "default"
        return eval(self.default, self.ctx)

    @cached_property
    def value(self) -> Any:
        """Parse once per binding. Overrides are data, only defaults are expressions."""
        raw = self.raw_value
        if self.parser is bool:
            return bool_parser(raw)
        if self.parser is not None:
            return self.parser(raw)
        return raw


class ConfigOptionConstruct(ConfigElement):
    def __init__(self, name, parameters, doc):
        self._parameters = parameters
        super(ConfigOptionConstruct, self).__init__(name, None, doc)

    @property
    def value(self):
        raise NotImplementedError


class ExternalConfigMissingError(Exception):
    def __init__(self, source, filetype):
        self.source = source
        self.filetype = filetype


class ExternalConfigFormatError(Exception):
    def __init__(self, source, filetype):
        self.source = source
        self.filetype = filetype


class ExternalConfigKeyError(Exception):
    def __init__(self, source, key):
        self.source = source
        self.key = key


class ConfigSourceDoesNotProvideKey(ExternalConfigKeyError):
    pass


class ConfigSourceDoesNotContainKey(ExternalConfigKeyError):
    def __init__(self, source, key, key_path):
        super(ConfigSourceDoesNotContainKey, self).__init__(source, key)
        self.key_path = key_path


class ConfigSourceBase(object):
    def get(self, key):
        raise NotImplementedError


class ConfigExternalSource(ConfigSourceBase):
    def __init__(self, path, keymap):
        self._path = path
        self._keymap: dict = keymap

    @property
    def path(self):
        return self._path

    def get(self, key):
        if key not in self._keymap.keys():
            raise ConfigSourceDoesNotProvideKey(self._path, key)
        return self._get(self._keymap[key])

    def _get(self, key_path):
        raise NotImplementedError


class ConfigExternalJSONSource(ConfigExternalSource):
    """Map option names to colon-separated object paths, or "" for the document."""

    def __init__(
        self,
        path: str | Path,
        keymap: dict[str, str],
        *,
        _documents: dict[Path, object] | None = None,
    ) -> None:
        super().__init__(path, keymap)
        documents = {} if _documents is None else _documents
        filename = Path(os.path.expandvars(path)).resolve()
        if filename not in documents:
            try:
                with filename.open("rb") as stream:
                    documents[filename] = json.load(stream)
            except FileNotFoundError as exc:
                raise ExternalConfigMissingError(path, "json") from exc
        self._source = documents[filename]

    def _get(self, key_path: str) -> object:
        value = self._source
        if key_path == "":
            return value
        for crumb in key_path.split(":"):
            if not isinstance(value, dict) or crumb not in value:
                raise ConfigSourceDoesNotContainKey(self.path, None, key_path)
            value = value[crumb]
        return value


class ConfigExternalSources(ConfigSourceBase):
    """Ordered JSON sources declared by a trusted YAML list and its fragments."""

    def __init__(self, path: str | Path) -> None:
        self._path = path
        self._sources: list[ConfigExternalSource] = []
        self._load_external_sources()

    def _load_external_sources(self) -> None:
        entries = yml.load(self._path)
        if not isinstance(entries, list):
            raise ValueError(f"{self._path}: expected a list of external sources")
        documents: dict[Path, object] = {}
        for index, entry in enumerate(entries):
            where = f"{self._path} source {index + 1}"
            if not isinstance(entry, dict):
                raise ValueError(f"{where}: expected a mapping")
            path = entry.get("path")
            if not isinstance(path, str) or not path.strip():
                raise ValueError(f"{where}: expected a non-empty path")
            if entry.get("format") != "json":
                raise ExternalConfigFormatError(path, entry.get("format"))
            required = entry.get("required", False)
            if not isinstance(required, bool):
                raise ValueError(f"{where}: required must be a boolean")
            keymap = entry.get("keymap")
            if not isinstance(keymap, dict) or not all(
                isinstance(key, str) and isinstance(target, str)
                for key, target in keymap.items()
            ):
                raise ValueError(f"{where}: keymap must map names to string paths")
            try:
                source = ConfigExternalJSONSource(path, keymap, _documents=documents)
            except ExternalConfigMissingError:
                if required:
                    raise
                continue
            self._sources.append(source)

    def get(self, key: str) -> object:
        """Return the first present value, including null, or signal a missing key."""
        for source in self._sources:
            try:
                return source.get(key)
            except ExternalConfigKeyError:
                continue
        raise ExternalConfigKeyError(self._path, key)


class ConfigManager(object):
    """Load configuration once, eagerly by default or on first public use."""

    def __init__(self, prefix, legacy, excluded, appname=None, *, lazy: bool = False):
        self._init_lock = RLock()
        self._init_owner: int | None = None
        self._init_error: Exception | None = None
        self._ready = False
        self._legacy_name = legacy
        self._prefix = prefix
        self._excluded = excluded
        self.APPNAME = appname

        self._instance_config = None
        self._local_config = None
        self._external_configs: ConfigExternalSources | None = None
        self._environment_overrides = None
        self._modules_loaded: list[str] = []
        self._current_plugin: str | None = None
        self._declared_by: dict[str, str] = {}
        self._legacy = None
        self._docs = []

        if not lazy:
            self.init()

    def __getattribute__(self, name: str) -> Any:
        # Import machinery must be able to read package metadata without startup.
        # Once ready, normal reads do not need to acquire a lock.
        if not name.startswith("_") and name != "init" and not self._ready:
            if self._init_owner != get_ident():
                self.init()
        return object.__getattribute__(self, name)

    def init(self) -> None:
        """Initialise once. Concurrent readers wait, including for early values."""
        with self._init_lock:
            if self._ready:
                return
            if self._init_error is not None:
                raise self._init_error.with_traceback(None)
            if self._init_owner is not None:
                raise RuntimeError("Recursive configuration initialisation")
            self._init_owner = get_ident()
            try:
                self._load_legacy(self._legacy_name)
                self._load_configs()
            except Exception as exc:
                # A plugin may already have changed process state. Do not rerun it.
                self._init_error = exc
                raise
            else:
                self._ready = True
            finally:
                self._init_owner = None

    def _load_legacy(self, m_name):
        if not m_name:
            return
        logger.debug("Loading legacy configuration from {0}".format(m_name))
        self._legacy = importlib.import_module(m_name)

    @property
    def legacy(self):
        return self._legacy

    def _plugin_plan(self) -> list[tuple[str, Callable]]:
        """Validate every direct plugin and its dependencies before invoking loaders."""
        names = [
            name for name in get_namespace_package_names(self._prefix)
            if name not in self._excluded
        ]
        available = set(names)
        graph: dict[str, tuple[str, ...]] = {}
        loaders: dict[str, Callable] = {}
        for name in names:
            plugin = importlib.import_module(name)
            depends = getattr(plugin, "depends", None)
            load = getattr(plugin, "load", None)
            if not isinstance(depends, Iterable) or isinstance(depends, (str, bytes, Mapping)):
                raise TypeError(f"{name}.depends must be a collection of plugin names")
            dependencies = tuple(depends)
            if any(not isinstance(dep, str) or not dep.strip() for dep in dependencies):
                raise TypeError(f"{name}.depends must contain non-empty plugin names")
            for dep in dependencies:
                if dep not in available:
                    reason = "excluded" if dep in self._excluded else "missing"
                    raise ValueError(f"{name} requires {reason} plugin {dep}")
            if (
                not callable(load)
                or inspect.iscoroutinefunction(load)
                or inspect.isgeneratorfunction(load)
                or inspect.isasyncgenfunction(load)
            ):
                raise TypeError(f"{name} must define synchronous load(manager)")
            try:
                inspect.signature(load).bind(self)
            except (ValueError, TypeError) as exc:
                raise TypeError(f"{name}.load must accept a manager argument") from exc
            graph[name] = dependencies
            loaders[name] = load

        try:
            return [(name, loaders[name]) for name in TopologicalSorter(graph).static_order()]
        except CycleError as exc:
            chain = " -> ".join(exc.args[1])
            raise ValueError(f"Configuration dependency cycle: {chain}") from exc

    def _load_configs(self) -> None:
        """Run each loader once. Failure stops startup without undoing earlier effects."""
        for name, load in self._plugin_plan():
            logger.debug("Loading configuration plugin %s", name)
            self._current_plugin = name
            try:
                load(self)
            except Exception as exc:
                exc.add_note(f"While loading configuration plugin {name}")
                raise
            finally:
                self._current_plugin = None
            self._modules_loaded.append(name)

    def load_config_files(self) -> None:
        """Read instance files once, during initial configuration assembly."""
        if self._ready or self._instance_config is not None:
            raise RuntimeError("Configuration files can only be loaded once at startup")
        if os.path.exists(self.INSTANCE_CONFIG_FILE):
            logger.info("Loading Instance Config from {0}"
                         "".format(self.INSTANCE_CONFIG_FILE))
            self._instance_config = run_path(self.INSTANCE_CONFIG_FILE)
        else:
            self._instance_config = {}

        if os.path.exists(self.LOCAL_CONFIG_FILE):
            logger.info("Loading Local Config from {0}"
                         "".format(self.LOCAL_CONFIG_FILE))
            self._local_config = run_path(self.LOCAL_CONFIG_FILE)
        else:
            self._local_config = {}

        try:
            self._environment_overrides = {}
            if self.ALLOW_ENVIRONMENT_OVERRIDES:
                if self.ENVIRONMENT_OVERRIDE_PREFIX:
                    for key, value in os.environ.items():
                        if key.startswith(self.ENVIRONMENT_OVERRIDE_PREFIX):
                            logger.info("Environment Config Override : %s", key)
                            self._environment_overrides[key[len(self.ENVIRONMENT_OVERRIDE_PREFIX):]] = value
        except KeyError:
            pass

        manifest = Path(self.EXTERNAL_CONFIG_SOURCES)
        fragments = manifest.with_suffix(".d")
        if manifest.exists() or (
            fragments.is_dir() and any(
                entry.suffix in {".yaml", ".yml", ".d"} for entry in fragments.iterdir()
            )
        ):
            logger.debug("Loading external configuration maps from %s", manifest)
            self._external_configs = ConfigExternalSources(manifest)

    @property
    def INSTANCE_CONFIG(self):
        return self._instance_config

    @property
    def LOCAL_CONFIG(self):
        return self._local_config

    @property
    def EXTERNAL_CONFIG(self):
        return self._external_configs

    @property
    def ENVIRONMENT_OVERRIDES(self):
        return self._environment_overrides

    def load_elements(self, elements, doc=''):
        """
        Loads the constants and/or options in the provided list into
        the config namespace.

        :param elements: `list` of :class:`ConfigConstant` or
                          :class:`ConfigOption` or
                          :class:`ConfigOptionConstruct`
        :return: None
        """
        _doc_part = []
        owner = self._current_plugin or doc or "<direct declaration>"
        for element in elements:
            if element.name in self._declared_by:
                previous = self._declared_by[element.name]
                raise ValueError(
                    f"Duplicate configuration setting {element.name!r} in {owner}, "
                    f"first declared by {previous}"
                )
            if element.name in self.__dict__ or hasattr(type(self), element.name):
                raise ValueError(f"Setting {element.name!r} in {owner} conflicts with the manager")
            self._declared_by[element.name] = owner
            element.ctx = self.__dict__
            element.ctx['os'] = os
            try:
                value = element.value
            except Exception as exc:
                if element.masked:
                    # Parser messages can include the entire input.
                    raise ValueError(f"Failed to resolve masked setting {element.name}") from None
                exc.add_note(f"While resolving configuration setting {element.name}")
                raise
            setattr(self, element.name, value)
            _doc_part.append(element.doc_render())
        self._docs.append([_doc_part, doc])

    def instance_path(self, path):
        return os.path.join(self.INSTANCE_ROOT, path)

    @property
    def docs(self):
        return self._docs

    def doc_render(self):
        """Returns a dictionary of documentation for the options.

        The dictionary is keyed by the names of the option groups. 
        The value for each group is a dictionary keyed by the names 
        of the options in that group. 
        
        Each option value is a dictionary with the keys:
        
        doc
            The documentation string for the option.

        default
            The default value for the option.

        value
            The value of the option after all configuration files have been
            read.

        source
            The filename of the configuration file from which the option was
            read, or None if the option was not read from a configuration
            file.

        (doc generated mostly by GitHub Copilot)

        """
        rv = {}
        for section, name in self._docs:
            items = {}
            for oname, doc, default, masked_value, source in section:
                items[oname] = {'doc': doc, 'default': default,
                                'value': masked_value, 'source': source}
            rv[name] = items
        return rv

    def json_render(self):
        """Render the config as a dict suitable for JSON encoding.

        The structure is as follows:

            {
                'section1': {
                    'item1': {
                        'value': 'value1',
                        'source': 'source1',
                    },
                    'item2': {
                        'value': 'value2',
                        'source': 'source2',
                    },
                },
                'section2': {
                    'item1': {
                        'value': 'value1',
                        'source': 'source1',
                    },
                    'item2': {
                        'value': 'value2',
                        'source': 'source2',
                    },
                },
            }

        (doc generated mostly by GitHub Copilot)

        :returns: a dict of the config.
        """
        rv = {}
        for section, name in self._docs:
            items = {}
            for oname, doc, default, masked_value, source in section:
                items[oname] = {'value': masked_value, 'source': source}
            rv[name] = items
        return rv

    def log_render(self):
        """This method logs the rendered configuration. It loops through
        the sections and names of the configuration, and prints the
        value of each option, as well as its source (the file in which
        it was defined). The value is masked if the option is sensitive.

        (doc generated mostly by GitHub Copilot)
        """
        for section, name in self._docs:
            logger.info('--------------------------------')
            logger.info(f"{name.upper()} : ")
            for oname, _, _, masked_value, source in section:
                logger.info("    {0:30} :  {1}     ({2})".format(oname, masked_value, source))


class InstanceNotFoundError(FileNotFoundError):
    """No default instance directory exists."""


def _instance_candidates(instance_name: str) -> list[Path]:
    if (not instance_name or instance_name in {".", ".."}
            or "/" in instance_name or "\\" in instance_name):
        raise ValueError("Expected a non-empty Tendril instance name without separators")
    override = os.environ.get("TENDRIL_INSTANCE_ROOT")
    if override is not None:
        if not override.strip():
            raise ValueError("TENDRIL_INSTANCE_ROOT cannot be empty")
        return [Path(override).expanduser().absolute()]
    home = Path.home()
    roots = [home / f".{instance_name}" / "tendril", Path("/etc") / instance_name / "tendril"]
    if instance_name == "tendril":
        roots.append(home / ".tendril")
    return roots


def _instance_root(candidates: list[Path], instance_name: str) -> Path:
    for root in candidates:
        if not root.exists():
            continue
        if not root.is_dir():
            raise NotADirectoryError(str(root))
        redirect = root / "redirect"
        if redirect.exists():
            target = redirect.read_text(encoding="utf-8").strip()
            if not target:
                raise ValueError(f"Empty instance redirect: {redirect}")
            root = root / Path(target).expanduser()
            if not root.is_dir():
                raise FileNotFoundError(f"Invalid instance redirect {redirect}: {root}")
        return root
    if "TENDRIL_INSTANCE_ROOT" in os.environ:
        raise FileNotFoundError(f"Missing TENDRIL_INSTANCE_ROOT: {candidates[0]}")
    if instance_name != "tendril" or "TENDRIL_INSTANCE_NAME" in os.environ:
        raise FileNotFoundError(f"Missing requested Tendril instance {instance_name!r}")
    raise InstanceNotFoundError("No default Tendril instance")


def generate_constants(instance_name: str):
    candidates = _instance_candidates(instance_name)
    root = _instance_root(candidates, instance_name)
    # ConfigConstant accepts Python expressions. Quote user-supplied literals.
    config_constants_basic = [
        ConfigConstant("INSTANCE_NAME", repr(instance_name), "Instance name."),
        ConfigConstant("INSTANCE_ROOT_CANDIDATES", repr([str(p) for p in candidates]),
                       "Instance directories in search order."),
        ConfigConstant("INSTANCE_ROOT", repr(str(root)), "Selected instance directory."),
    ]

    config_constants_environment = [
        ConfigConstant(
            'ALLOW_ENVIRONMENT_OVERRIDES',
            "True",
            'Whether config options can be overridden from the environment.'
        ),
        ConfigConstant(
            'ENVIRONMENT_OVERRIDE_PREFIX',
            "'{}_'.format(INSTANCE_NAME.upper())",
            'Environment variable name prefix.'
        ),
    ]

    config_constants_redirected = [
        ConfigConstant(
            'INSTANCE_CONFIG_FILE',
            "os.path.join(INSTANCE_ROOT, 'instance_config.py')",
            'Path to the tendril instance configuration.'
        ),
        ConfigConstant(
            'LOCAL_CONFIG_FILE',
            "os.path.join(INSTANCE_ROOT, 'local_config_overrides.py')",
            'Path to local overrides to the instance configuration.'
        ),
    ]

    config_constants_external = [
        ConfigConstant(
            'EXTERNAL_CONFIG_SOURCES',
            "os.path.join(INSTANCE_ROOT, 'external_configs.yaml')",
            "Path to a yaml definition file mapping to external config sources."
        )
    ]
    return config_constants_environment, config_constants_basic, config_constants_redirected, config_constants_external


def install_config(manager, instance_name):
    config_constants_environment, \
    config_constants_basic, \
    config_constants_redirected, \
    config_constants_external = generate_constants(instance_name)

    manager.load_elements(config_constants_basic,
                          doc="Tendril Default Instance Root")

    manager.load_elements(config_constants_environment,
                          doc="Environment Variable Override Configuration")

    logger.info("Using Instance Root {}".format(manager.INSTANCE_ROOT))

    manager.load_elements(config_constants_redirected,
                          doc="Tendril Configuration Paths")

    manager.load_elements(config_constants_external,
                          doc="External Configuration Sources")

    manager.load_config_files()
    
