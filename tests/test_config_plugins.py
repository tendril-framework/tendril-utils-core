"""Exercise real imports across two portions of a disposable namespace."""

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from tendril.utils.config import ConfigManager


@pytest.fixture
def roots(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Path, Path]]:
    first = tmp_path / "first" / "fixture_plugins"
    second = tmp_path / "second" / "fixture_plugins"
    for root in (second, first):
        root.mkdir(parents=True)
        monkeypatch.syspath_prepend(str(root.parent))
    try:
        yield first, second
    finally:
        for name in tuple(sys.modules):
            if name == "fixture_plugins" or name.startswith("fixture_plugins."):
                sys.modules.pop(name)


def plugin(root: Path, name: str, requires: list[str], body: str = "pass") -> None:
    dependencies = [f"fixture_plugins.{dep}" for dep in requires]
    (root / f"{name}.py").write_text(
        "from tendril.utils.config import ConfigConstant, ConfigOption\n"
        f"depends = {dependencies!r}\n"
        "def load(manager):\n"
        f"    {body}\n"
    )


def test_diamond_and_one_time_startup(roots: tuple[Path, Path]) -> None:
    first, second = roots
    plugin(first, "a", ["b", "c"], "manager.RESULT = manager.B + manager.C")
    plugin(first, "b", ["d"], "manager.B = manager.D + 1")
    plugin(second, "c", ["d"], "manager.C = manager.D + 2")
    plugin(second, "d", [], "manager.D = getattr(manager, 'D', 0) + 1")
    (second / "skip.py").write_text("raise AssertionError('excluded plugin imported')")
    manager = ConfigManager(
        "fixture_plugins", None, ["fixture_plugins.skip"], lazy=True
    )
    assert manager.RESULT == 5
    manager.init()
    assert manager.D == 1
    with pytest.raises(RuntimeError, match="once"):
        manager.load_config_files()


@pytest.mark.parametrize("excluded", [True, False])
def test_missing_dependency(roots: tuple[Path, Path], excluded: bool) -> None:
    first, second = roots
    plugin(first, "a", [], "raise AssertionError('premature execution')")
    plugin(second, "b", ["missing"])
    if excluded:
        (second / "missing.py").write_text("raise AssertionError('excluded')")
    manager = ConfigManager(
        "fixture_plugins",
        None,
        ["fixture_plugins.missing"] if excluded else [],
        lazy=True,
    )
    reason = "excluded" if excluded else "missing"
    with pytest.raises(
        ValueError,
        match=rf"fixture_plugins.b requires {reason} plugin fixture_plugins.missing",
    ):
        manager.init()


@pytest.mark.parametrize("self_cycle", [False, True])
def test_cycle(roots: tuple[Path, Path], self_cycle: bool) -> None:
    first, second = roots
    plugin(first, "a", [], "raise AssertionError('premature execution')")
    plugin(second, "b", ["b" if self_cycle else "c"])
    plugin(second, "c", ["b"])
    with pytest.raises(ValueError, match="dependency cycle") as exc:
        ConfigManager("fixture_plugins", None, [])
    assert "fixture_plugins.b" in str(exc.value)
    if not self_cycle:
        assert "fixture_plugins.c" in str(exc.value)


@pytest.mark.parametrize(
    "definition",
    [
        "depends = 'abc'\ndef load(m): pass",
        "depends = [None]\ndef load(m): pass",
        "depends = []\ndef load(): pass",
        "depends = []\nasync def load(m): pass",
        "depends = []\ndef load(m): yield m",
        "depends = []\nasync def load(m): yield m",
        "depends = []",
        "def load(m): pass",
    ],
)
def test_bad_plugin(roots: tuple[Path, Path], definition: str) -> None:
    first, second = roots
    plugin(first, "a", [], "raise AssertionError('premature execution')")
    (second / "broken.py").write_text(definition)
    with pytest.raises(TypeError, match="fixture_plugins.broken"):
        ConfigManager("fixture_plugins", None, [])


@pytest.mark.parametrize("same", [True, False])
def test_duplicates(roots: tuple[Path, Path], same: bool) -> None:
    first, second = roots
    one = "ConfigConstant('PORT', '1', '')"
    two = "ConfigOption('PORT', '1/0', '')"
    if same:
        plugin(first, "a", [], f"manager.load_elements([{one}, {two}])")
    else:
        plugin(first, "a", [], f"manager.load_elements([{one}])")
        plugin(second, "b", ["a"], f"manager.load_elements([{two}])")
    with pytest.raises(
        ValueError, match="Duplicate configuration setting 'PORT'"
    ) as exc:
        ConfigManager("fixture_plugins", None, [])
    assert "fixture_plugins.a" in str(exc.value)
    if not same:
        assert "fixture_plugins.b" in str(exc.value)


def test_reserved_name(roots: tuple[Path, Path]) -> None:
    plugin(
        roots[0], "a", [], "manager.load_elements([ConfigConstant('init', '1', '')])"
    )
    with pytest.raises(ValueError, match="init.*conflicts with the manager"):
        ConfigManager("fixture_plugins", None, [])


def test_terminal_failure(roots: tuple[Path, Path], tmp_path: Path) -> None:
    first, second = roots
    marker = tmp_path / "effects"
    plugin(
        first,
        "start",
        [],
        f"__import__('pathlib').Path({str(marker)!r}).touch(exist_ok=False)",
    )
    plugin(second, "stop", ["start"], "raise LookupError('bad input')")
    plugin(second, "after", ["stop"], "raise AssertionError('continued')")
    manager = ConfigManager("fixture_plugins", None, [], lazy=True)
    for _ in range(2):
        with pytest.raises(LookupError, match="bad input") as exc:
            manager.init()
        assert "fixture_plugins.stop" in " ".join(exc.value.__notes__)
    assert marker.exists()
