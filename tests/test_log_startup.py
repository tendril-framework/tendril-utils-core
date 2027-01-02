"""Isolate global logging changes from pytest and its plugins."""

import json
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import pytest


def _run(code: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            f"import sys; sys.path[:] = {sys.path!r}\n" + dedent(code),
        ],
        check=False,
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert "Logging error in Loguru" not in result.stderr
    return result


@pytest.mark.parametrize("late", [True, False])
def test_application_startup(tmp_path: Path, late: bool) -> None:
    code = """
    import logging
    from types import SimpleNamespace
    from loguru import logger
    host = logging.NullHandler()
    logging.root.handlers = [host]
    logging.root.setLevel(logging.ERROR)
    vendor = logging.getLogger("urllib3.connectionpool")
    vendor.addHandler(host)
    vendor.propagate = False
    from tendril.utils import log
    early = log.get_logger("x.worker")
    assert early.getEffectiveLevel() == logging.ERROR
    assert vendor.handlers == [host] and not vendor.propagate
    assert logging.root.handlers == [host]
    cfg = SimpleNamespace(
        LOG_LOGGER_LEVELS={"urllib3.connectionpool": "DEBUG", "x.worker": "DEBUG",
                           "late": "DEBUG", "partner": "DEBUG"},
        LOG_LEVEL="INFO", LOG_PATH="app.log", JSON_LOGS=False, LOG_INCLUDE_HOSTNAME=False,
        LOG_COMPACT_TS=True, LOG_COMPACT_TS_READABLE=True, LOG_COMPACT_SOURCE=True,
        LOG_COMPACT_SOURCE_MAXLEN=18, LOG_COMPACT_LEVEL=True, LOG_COMPACT_LEVEL_ICON=False,
    )
    if LATE:
        log.apply_config(cfg)
        assert logging.root.handlers == [host]
        assert vendor.handlers == [host]
        assert not __import__("os").path.exists("app.log")
    log.init()
    if not LATE:
        assert vendor.level == logging.WARNING
        log.apply_config(cfg)
    previous = logging.root.handlers[:]
    log.init()
    assert logging.root.handlers == previous and len(previous) == 1
    assert vendor.propagate and not vendor.handlers
    assert all(item.level == logging.DEBUG for item in
               (early, vendor, log.get_logger("late"), logging.getLogger("partner")))
    vendor.debug("vendor-debug")
    early.info("early-event")
    cfg.LOG_LOGGER_LEVELS = {}
    cfg.LOG_LEVEL = "WARNING"
    cfg.LOG_COMPACT_SOURCE = False
    log.apply_config(cfg)
    assert early.level == vendor.level == logging.WARNING
    assert logging.getLogger("partner").level == logging.NOTSET
    assert logging.getLogger("pika.connection").level == logging.ERROR
    vendor.debug("muted")
    vendor.warning("once-only")
    log.set_logger_level(vendor.name, "DEBUG")
    vendor.debug("resumed")
    logger.complete()
    """
    result = _run(code.replace("LATE", repr(late)), tmp_path)
    for event in ("vendor-debug", "early-event", "once-only", "resumed"):
        assert result.stdout.count(event) == 1
    assert "muted" not in result.stdout
    contents = (tmp_path / "app.log").read_text()
    assert contents.count("once-only") == 1
    assert "early-event" in contents and "vendor-debug" not in contents


def test_versions_owns_logging_without_instance(tmp_path: Path) -> None:
    result = _run(
        """
    import logging
    from tendril.utils import log, versions
    versions.find_spec = lambda name: None
    versions.main()
    assert isinstance(logging.root.handlers[0], log.InterceptHandler)
    logging.getLogger("vendor").warning("console-event")
    """,
        tmp_path,
    )
    assert "tendril" in json.loads(result.stdout)
    assert result.stderr.count("console-event") == 1
