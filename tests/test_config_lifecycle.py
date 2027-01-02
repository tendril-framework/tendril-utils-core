"""Behaviour of eager and lazy managers without the application distribution."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from tendril.utils.config import ConfigManager


def test_eager_default_and_lazy_failure() -> None:
    calls = []

    class PluginFailure(ConfigManager):
        def _load_configs(self) -> None:
            calls.append(1)
            self.EARLY = "partial"
            raise ValueError("bad option")

    with pytest.raises(ValueError, match="bad option"):
        PluginFailure("isolated", None, [])
    manager = PluginFailure("isolated", None, [], lazy=True)
    assert len(calls) == 1
    with pytest.raises(ValueError, match="bad option"):
        manager.init()
    with pytest.raises(ValueError, match="bad option"):
        _ = manager.EARLY
    assert len(calls) == 2


def test_readers_wait_for_complete_configuration() -> None:
    entered, release, reading = Event(), Event(), Event()
    calls = []

    class SlowManager(ConfigManager):
        def _load_configs(self) -> None:
            calls.append(1)
            self.NAME = "first"
            entered.set()
            assert release.wait(5)
            self.NAME += "-ready"

    manager = SlowManager("isolated", None, [], lazy=True)

    def read() -> str:
        reading.set()
        return manager.NAME

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(manager.init)
        try:
            assert entered.wait(5)
            second = pool.submit(read)
            assert reading.wait(5)
            assert not second.done()
        finally:
            release.set()
        first.result(timeout=5)
        assert second.result(timeout=5) == "first-ready"
    manager.init()
    assert calls == [1]


def test_recursive_init_is_diagnosed() -> None:
    class RecursiveManager(ConfigManager):
        def _load_configs(self) -> None:
            self.init()

    with pytest.raises(RuntimeError, match="Recursive"):
        RecursiveManager("isolated", None, [], lazy=True).init()
