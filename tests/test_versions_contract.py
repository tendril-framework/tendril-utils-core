"""Public behaviours to preserve during the namespace migration."""

import sys
from pathlib import Path

import pytest

from tendril.utils import versions


def test_discovery_is_direct_and_does_not_import_providers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    name = "versions_direct_fixture"
    root = tmp_path / name
    package = root / "provider"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("raise RuntimeError('imported provider')")
    (package / "nested.py").touch()
    (root / "standalone.py").touch()
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        assert sorted(versions.get_namespace_package_names(name)) == [
            f"{name}.provider",
            f"{name}.standalone",
        ]
        assert f"{name}.provider" not in sys.modules
    finally:
        sys.modules.pop(name, None)


def test_application_can_extend_version_report(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(versions, "_packages", set())
    monkeypatch.setattr(versions, "_prefixes", {"tendril"})
    monkeypatch.setattr(versions, "get_version", lambda name: "1.2")
    monkeypatch.setattr(
        versions, "get_versions", lambda prefix: [(f"{prefix}-tools", "3.4")]
    )
    versions.register_package("standalone")
    versions.register_prefix("example")
    assert versions.versions() == {
        "standalone": "1.2",
        "example": {"example-tools": "3.4"},
        "tendril": {"tendril-tools": "3.4"},
    }


def test_locations_and_import_precedence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    name = "versions_split_fixture"
    first, second, resources = (tmp_path / key / name for key in ("a", "b", "c"))
    for root in (resources, second, first):
        root.mkdir(parents=True)
        monkeypatch.syspath_prepend(str(root.parent))
    for root in (first, second):
        (root / "plugins").mkdir()
        (root / "plugins" / "nested.py").touch()
        (root / "same.py").write_text("raise AssertionError()")
        (root / "provider").mkdir()
    (second / "provider" / "__init__.py").write_text("raise AssertionError()")
    (resources / "data.txt").touch()
    (resources / "__pycache__").mkdir()
    try:
        assert versions.get_namespace_package_locations(name) == {
            str(first),
            str(second),
            str(resources),
        }
        expected = {
            f"{name}.plugins": (str(first / "plugins"), str(second / "plugins")),
            f"{name}.provider": (str(second / "provider"),),
            f"{name}.same": (str(first / "same.py"),),
        }
        assert sorted(versions.get_namespace_package_names(name)) == sorted(expected)
        assert versions.get_namespace_packages(name) == expected
        assert not sys.modules.keys() & expected.keys()
    finally:
        sys.modules.pop(name, None)


def test_rehydrate(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    monkeypatch.setattr(versions, "_configured", (frozenset(), frozenset()))
    monkeypatch.setattr(versions, "_packages", set())
    monkeypatch.setattr(versions, "_prefixes", {"tendril"})
    monkeypatch.setattr(versions, "get_version", lambda name: "1")
    monkeypatch.setattr(versions, "get_versions", lambda prefix: [])
    versions.register_package("keep")
    versions.register_prefix("app")
    cfg = SimpleNamespace(
        VERSION_PREFIXES=["app", "old"], VERSION_PACKAGES=["keep", "extra"]
    )
    versions.apply_config(cfg)
    versions.apply_config(cfg)
    assert set(versions.versions()) == {"keep", "extra", "app", "old", "tendril"}
    cfg.VERSION_PREFIXES = []
    for invalid in ("one", [1], [""], None):
        cfg.VERSION_PACKAGES = invalid
        with pytest.raises(ValueError, match="VERSION_PACKAGES"):
            versions.apply_config(cfg)
        assert "old" in versions.versions()
    cfg.VERSION_PACKAGES = ["new"]
    versions.apply_config(cfg)
    assert set(versions.versions()) == {"keep", "app", "new", "tendril"}


def test_cli_lazy_initialisation(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import json

    from tendril.utils import log
    from tendril.utils.config import InstanceNotFoundError

    # Full logging takeover runs in a separate process in test_log_startup.
    monkeypatch.setattr(log, "init", lambda *, console: None)

    class Manager:
        @property
        def INSTANCE_ROOT(self) -> str:
            print("startup diagnostic")
            versions.register_package("versions-test-missing")
            return "/instance"

    monkeypatch.setattr(versions, "_packages", set())
    monkeypatch.setitem(sys.modules, "tendril.config", Manager())
    versions.main()
    assert (
        json.loads(capsys.readouterr().out)["versions-test-missing"] == "Not Installed"
    )

    def fail(name: str) -> None:
        raise InstanceNotFoundError()

    monkeypatch.setattr(versions, "import_module", fail)
    versions.main()
    assert "tendril" in json.loads(capsys.readouterr().out)

    def broken(name: str) -> None:
        raise ModuleNotFoundError("broken plugin")

    monkeypatch.setattr(versions, "import_module", broken)
    with pytest.raises(ModuleNotFoundError, match="broken plugin"):
        versions.main()


def test_manager_rejects_invalid_plugin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tendril.utils.config import ConfigManager

    name = "invalid_plugins_fixture"
    (tmp_path / name / "empty").mkdir(parents=True)
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        with pytest.raises(TypeError, match="invalid_plugins_fixture.empty"):
            ConfigManager(name, None, [])
    finally:
        sys.modules.pop(name + ".empty", None)
        sys.modules.pop(name, None)


def test_boolean_parser() -> None:
    from tendril.utils.config import bool_parser

    assert bool_parser("YES")
    assert not bool_parser("Off")
    with pytest.raises(ValueError):
        bool_parser("unexpected")
