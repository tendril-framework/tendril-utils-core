"""Independent checks for palette data and distribution discovery."""

import sys
from pathlib import Path

import pytest

from tendril.utils import colors, versions


def test_tableau20_normalised_rgb() -> None:
    palette = colors.tableau20
    assert len(palette) == len(set(palette)) == 20
    assert palette[0] == (31 / 255, 119 / 255, 180 / 255)
    for red, green, blue in palette:
        assert all(0 <= channel <= 1 for channel in (red, green, blue))


def test_distribution_version_and_missing_package() -> None:
    assert versions.get_version("pytest") == pytest.__version__
    assert versions.get_version("tendril-nonexistent-test-fixture") == "Not Installed"


def test_discover_modules_across_two_roots(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    namespace = "core_discovery_fixture"
    for name in ("first", "second"):
        root = tmp_path / name
        folder = root / namespace
        folder.mkdir(parents=True)
        (folder / f"{name}.py").write_text(
            "raise AssertionError('discovery imported a provider')\n", encoding="utf-8"
        )
        monkeypatch.syspath_prepend(str(root))

    try:
        assert set(versions.get_namespace_package_names(namespace)) == {
            f"{namespace}.first",
            f"{namespace}.second",
        }
    finally:
        sys.modules.pop(namespace, None)
