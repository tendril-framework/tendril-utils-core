# Copyright (C) 2015 Chintalagiri Shashank
#
# This file is part of Tendril.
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
The Log Utils Module (:mod:`tendril.utils.log`)
===============================================

This module provides utilities to deal with logging systems. The intent of
having this module instead of using :mod:`logging` directly is to allow the
injection of various default parameters and options into all the loggers
used from a central place, instead of littering them throughout the
modules.

Application entry points call ``init()`` to take ownership of process logging.
Importing this module and loading settings leave host handlers intact.

.. rubric:: Usage Example

>>> from tendril.utils import log
>>> logger = log.get_logger(__name__, log.DEFAULT)

"""

import logging
import os
import socket
import sys
from importlib import import_module
from typing import TYPE_CHECKING, Protocol, TextIO, cast

if TYPE_CHECKING:
    from loguru import Record

from loguru import logger

CRITICAL = logging.CRITICAL
ERROR = logging.ERROR
WARNING = logging.WARNING
INFO = logging.INFO
DEBUG = logging.DEBUG

#: The default log level for all loggers created through this module,
#: unless otherwise specified at the time of instantiation.
DEFAULT = logging.INFO
_hostname = socket.gethostname()
_rename_modules = False
_names = {}
_source_maxlen = 15
identifier = ""


class _Settings(Protocol):
    LOG_LEVEL: int | str
    LOG_LOGGER_LEVELS: dict[str, int | str]
    LOG_PATH: str
    JSON_LOGS: bool
    LOG_COMPACT_TS: bool
    LOG_COMPACT_TS_READABLE: bool
    LOG_INCLUDE_HOSTNAME: bool
    LOG_HOSTNAME_PREFIX: str
    LOG_COMPACT_LEVEL: bool
    LOG_COMPACT_LEVEL_ICON: bool
    LOG_COMPACT_SOURCE: bool
    LOG_COMPACT_SOURCE_MAXLEN: int


logger_levels: dict[str, int] = {}
loggers: dict[str, logging.Logger] = {}
_quiet = {
    "watchdog.observers.inotify_buffer": logging.WARNING,
    "requests.packages.urllib3.connectionpool": logging.WARNING,
    "passlib.registry": logging.WARNING,
    "passlib.utils.compat": logging.WARNING,
    "appenlight_client.utils": logging.WARNING,
    "appenlight_client.timing": logging.WARNING,
    "appenlight_client.client": logging.WARNING,
    "appenlight_client.transports.requests": logging.WARNING,
    "pika.callback": logging.WARNING,
    "pika.channel": logging.WARNING,
    "pika.heartbeat": logging.WARNING,
    "pika.connection": logging.ERROR,
    "pika.adapters.base_connection": logging.WARNING,
    "pika.adapters.blocking_connection": logging.WARNING,
    "pika.adapters.select_connection": logging.WARNING,
    "urllib3.connectionpool": logging.WARNING,
    "matplotlib": logging.WARNING,
    "matplotlib.font_manager": logging.WARNING,
    "matplotlib.backends": logging.WARNING,
    "parso.python.diff": logging.WARNING,
    "parso.cache": logging.WARNING,
    "grafana_client.api": logging.WARNING,
}
_requested: dict[str, int] = {}
_previous: dict[str, int] = {}
_active = False
_console: TextIO | None = None
_pending: _Settings | None = None


def _time_fmt(config: _Settings) -> str:
    """
    Return a time format string for use with the log formatter.

    The returned string is used by the log formatter to format the time
    portion of the log message.

    The time format string is determined by the configuration options
    LOG_COMPACT_TS and LOG_COMPACT_TS_READABLE.

    LOG_COMPACT_TS is a boolean option that determines whether the log
    formatter should use a compact format for the time portion of the log
    message.

    LOG_COMPACT_TS_READABLE is a boolean option that determines whether the
    log formatter should use a human-readable format for the time portion of
    the log message when the compact format is selected.

    (doc generated mostly by GitHub Copilot)

    Args:
        config: A Config object.

    Returns:
        A format string for use with the log formatter.
    """
    if config.LOG_COMPACT_TS:
        if config.LOG_COMPACT_TS_READABLE:
            return "{time:%m-%d %H%M.%S}"
        return "{time:%s}"
    return "{time:YYYY-MM-DD HH:mm:ss.SSS}"


def _hostname_fmt(config: _Settings) -> str:
    """Add hostname to message if LOG_INCLUDE_HOSTNAME is set.

    If LOG_HOSTNAME_PREFIX is set, remove it from the hostname.

    (doc generated mostly by GitHub Copilot)
    """
    if config.LOG_INCLUDE_HOSTNAME:
        if config.LOG_HOSTNAME_PREFIX:
            return f" | {_hostname.removeprefix(config.LOG_HOSTNAME_PREFIX)}"
        else:
            return f" | {_hostname}"
    return ""


def _level_fmt(config: _Settings) -> str:
    """Return a format string that will be used to format the log level.
    The log level can be displayed as a compact string, a compact icon, or a
    full name.

    (doc generated mostly by GitHub Copilot)
    """
    if config.LOG_COMPACT_LEVEL:
        return "{level.name:^1.1}"
    if config.LOG_COMPACT_LEVEL_ICON:
        return "{level.icon:^1}"
    return "{level: <8}"


def _source_fmt(config: _Settings) -> str:
    """Return a format string that will format the message source.

    (doc generated mostly by GitHub Copilot)"""
    if config.LOG_COMPACT_SOURCE:
        return "{extra[name]}"
    return "{name}"


def _level(value: int | str) -> int:
    if isinstance(value, int):
        return value
    try:
        return logging.getLevelNamesMapping()[value.upper()]
    except KeyError:
        raise ValueError(f"Unknown logging level {value!r}") from None


def _apply_levels(default: int, levels: dict[str, int]) -> None:
    global DEFAULT, logger_levels
    DEFAULT = default
    logging.root.setLevel(default)
    # Undo only overrides installed by the last configuration.
    for name, original in _previous.items():
        logging.getLogger(name).setLevel(original)
    _previous.clear()
    for name, threshold in _quiet.items():
        logging.getLogger(name).setLevel(threshold)
    for name, item in loggers.items():
        item.setLevel(_requested.get(name, _quiet.get(name, default)))
    for name, level in levels.items():
        item = logging.getLogger(name)
        _previous[name] = item.level
        item.setLevel(level)
    logger_levels = levels


def apply_config(config: _Settings | None = None) -> None:
    """Remember settings until init, then refresh both outputs and named levels."""
    global _pending, identifier
    if config is None:
        config = cast(_Settings, import_module("tendril.config"))
    levels = {name: _level(value) for name, value in config.LOG_LOGGER_LEVELS.items()}
    default = _level(config.LOG_LEVEL)
    if not _active:
        _pending = config
        return
    _apply_levels(default, levels)
    identifier = _hostname_fmt(config)
    configure_console_logs(config)
    create_log_file(config)


def _log_fmt(config: _Settings) -> str:
    return (
        "<green>" + _time_fmt(config) + identifier + "</green> | "
        "<level>" + _level_fmt(config) + "</level> | "
        "<cyan>"
        + _source_fmt(config)
        + "</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> "
        "- <level><n>{message}</n></level>"
    )


def create_log_file(config: _Settings) -> None:
    logdir = os.path.split(config.LOG_PATH)[0]
    if logdir:
        os.makedirs(logdir, exist_ok=True)

    fmt = _log_fmt(config)
    logger.add(
        config.LOG_PATH,
        level="INFO",
        serialize=config.JSON_LOGS,
        enqueue=True,
        rotation="1 week",
        retention="14 days",
        format=fmt,
        catch=True,
        backtrace=True,
        diagnose=True,
    )
    logging.getLogger(__name__).info("Logging to: %s", config.LOG_PATH)


def configure_console_logs(config: _Settings) -> None:
    global _rename_modules, _source_maxlen
    _rename_modules = config.LOG_COMPACT_SOURCE
    if _rename_modules:
        _source_maxlen = config.LOG_COMPACT_SOURCE_MAXLEN
        _recalculate_names()

    def patcher(record: "Record") -> None:
        if _rename_modules:
            _shortname(record["name"], record["extra"])

    logger.configure(
        handlers=[
            {
                "sink": _console if _console is not None else sys.stdout,
                "serialize": False,
                "format": _log_fmt(config),
                "catch": True,
                "backtrace": True,
                "diagnose": True,
            }
        ],
        patcher=patcher,
    )


class InterceptHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        try:
            level: int | str = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame = sys._getframe()
        depth = 0
        while frame.f_back is not None and (
            depth == 0 or frame.f_code.co_filename == logging.__file__
        ):
            frame = frame.f_back
            depth += 1
        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def init(*, console: TextIO | None = None) -> None:
    """Take over once at application startup, before starting worker threads."""
    global _active, _pending, _console
    if _active:
        return
    _console = console if console is not None else sys.stdout
    logging.root.handlers = [InterceptHandler()]
    for item in list(logging.root.manager.loggerDict.values()):
        if isinstance(item, logging.Logger):
            item.handlers.clear()
            item.propagate = True
    logger.configure(
        handlers=[
            {
                "sink": _console if _console is not None else sys.stdout,
                "serialize": False,
            }
        ]
    )
    _apply_levels(DEFAULT, {})
    _active = True
    if _pending is not None:
        try:
            apply_config(_pending)
        except Exception:
            _active = False
            raise
        _pending = None


def _shortname(name: str | None, extra: dict) -> None:
    extra["name"] = _names.get(name, name)


_std_abbreviate = {"tendril": "t", "libraries": "lib"}
_never_abbreviate = ["db", "config", "mq"]
_never_abbreviate_before = []
_never_abbreviate_after = []


def _tlen(parts: list[str]) -> int:
    return sum([len(x) for x in parts]) + len(parts) - 1


def _recalculate_names() -> None:
    """This function is used to calculate the names of the
    modules that are used in the log messages. The names
    thus calculated are stored in the _names dictionary and
    used later via _shortname for each log message. This
    dictionary contains the full name of the module as the
    key, and the shortened name as the value.

    The shortened name is calculated by splitting the name
    into a list of parts, and then abbreviating the parts
    as needed using the tokens dictionary, which is
    recalculated at every call to this function.

    The parts are abbreviated if the length of the parts
    list is greater than the maximum length, and if the
    part is not in the list of parts that should never be
    abbreviated.

    The parts of the name are abbreviated by abbreviating
    the part to the shortest unique abbreviation.

    (doc generated mostly by GitHub Copilot)"""
    maxlen = _source_maxlen
    tokens = {}
    for name in _names:
        parts = name.split(".")[:-1]
        for part in parts:
            current = tokens.get(part, {"abbrev": part, "count": 0})
            current["count"] = current["count"] + 1
            tokens[part] = current
    for token in sorted(tokens.keys(), key=lambda x: tokens[x]["count"], reverse=True):
        if token in _std_abbreviate:
            tokens[token]["abbrev"] = _std_abbreviate[token]
            done = True
        elif token in _never_abbreviate:
            tokens[token]["abbrev"] = token
            done = True
        else:
            done = False
        alen = 0
        while not done and alen < len(token):
            alen = alen + 1
            abbrev = token[:alen]
            if abbrev not in [tokens[x]["abbrev"] for x in tokens]:
                tokens[token]["abbrev"] = abbrev
                done = True
    for name in _names:
        parts = name.split(".")
        for idx, part in enumerate(parts[:-1]):
            if part in _never_abbreviate:
                continue
            try:
                if parts[idx + 1] in _never_abbreviate_before:
                    continue
            except IndexError:
                pass
            try:
                if parts[idx - 1] in _never_abbreviate_after:
                    continue
            except IndexError:
                pass
            if _tlen(parts) > maxlen:
                parts[idx] = tokens[part]["abbrev"] + "."
            else:
                break
        _names[name] = ".".join(parts)


def _register_name(name: str) -> None:
    _names[name] = name
    if not _rename_modules:
        return
    _recalculate_names()


def get_logger(name: str, level: int | str | None = None) -> logging.Logger:
    """Get a named logger. Inherit host policy before init unless given a level."""
    if name in loggers:
        return loggers[name]
    item = logging.getLogger(name)
    if level is not None:
        _requested[name] = _level(level)
    if _active:
        item.setLevel(
            logger_levels.get(name, _requested.get(name, _quiet.get(name, DEFAULT)))
        )
    elif level is not None:
        item.setLevel(_requested[name])
    _register_name(name)
    loggers[name] = item
    return item


def set_logger_level(name: str, level: int | str) -> None:
    """Adjust a registered logger or, after init, any named standard logger."""
    if _active or name in loggers:
        logging.getLogger(name).setLevel(_level(level))


def known_loggers() -> dict[str, int]:
    return {k: v.level for k, v in loggers.items()}


getLogger = get_logger
