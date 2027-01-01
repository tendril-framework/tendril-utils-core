# Copyright (C) 2016-2019 Chintalagiri Shashank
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
"""Discover direct namespace children and report installed distributions."""

import pkgutil
import sys
from collections.abc import Iterator, Sequence
from contextlib import redirect_stdout
from importlib import import_module, metadata
from importlib.util import find_spec
from pathlib import Path
from typing import Protocol

import rich


def _roots(namespace: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(import_module(namespace).__path__))


def get_namespace_package_locations(namespace: str) -> set[str]:
    """Return all search roots, including portions containing only resources."""
    return set(_roots(namespace))


def get_namespace_package_names(namespace: str) -> Iterator[str]:
    """Import the parent only. Yield direct children once, in search-path order."""
    seen: set[str] = set()
    for root in _roots(namespace):
        names = {item.name for item in pkgutil.iter_modules([root])}
        directory = Path(root)
        if directory.is_dir():
            names.update(
                child.name
                for child in directory.iterdir()
                if child.name != "__pycache__"
                and child.name.isidentifier()
                and child.is_dir()
            )
        for name in sorted(names - seen):
            seen.add(name)
            yield f"{namespace}.{name}"


def get_namespace_packages(namespace: str) -> dict[str, tuple[str, ...]]:
    """Resolve package search paths or a module file without importing children."""
    result: dict[str, tuple[str, ...]] = {}
    for name in get_namespace_package_names(namespace):
        spec = find_spec(name)
        if spec is None:
            continue
        if spec.submodule_search_locations is not None:
            result[name] = tuple(dict.fromkeys(spec.submodule_search_locations))
        elif spec.origin is not None:
            result[name] = (spec.origin,)
    return result


_prefixes = {"tendril"}
_packages: set[str] = set()
_configured: tuple[frozenset[str], frozenset[str]] = (frozenset(), frozenset())


def register_prefix(prefix: str) -> None:
    _prefixes.add(prefix)


def register_package(package: str) -> None:
    _packages.add(package)


class _VersionConfig(Protocol):
    VERSION_PREFIXES: Sequence[str]
    VERSION_PACKAGES: Sequence[str]


def _entries(key: str, values: object) -> frozenset[str]:
    if not isinstance(values, (tuple, list)) or any(
        not isinstance(value, str) or not value.strip() for value in values
    ):
        raise ValueError(f"{key} requires a list of non-empty strings")
    return frozenset(value.strip() for value in values)


def apply_config(manager: _VersionConfig) -> None:
    """Replace configured selections together, retaining explicit registrations."""
    global _configured
    _configured = (
        _entries("VERSION_PREFIXES", manager.VERSION_PREFIXES),
        _entries("VERSION_PACKAGES", manager.VERSION_PACKAGES),
    )


def get_version(package: str) -> str:
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return "Not Installed"


def get_versions(prefix: str) -> list[tuple[str, str]]:
    packages = []
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        if name and name.startswith(prefix):
            packages.append((name, dist.version))
    return sorted(packages, key=lambda x: x[0])


class FeatureUnavailable(Exception):
    def __init__(self, feature: str | None = None, provider: str | None = None) -> None:
        self._feature = feature
        self._provider = provider

    def __repr__(self) -> str:
        return f"<FeatureUnavailable {self._feature}>\nThis feature might be provided by {self._provider}."


def versions() -> dict[str, str | dict[str, str]]:
    """Return explicit distributions and prefix groups. Groups win on key overlap."""
    prefixes, packages = _configured
    result: dict[str, str | dict[str, str]] = {
        name: get_version(name) for name in sorted(_packages | packages)
    }
    for prefix in sorted(_prefixes | prefixes):
        result[prefix] = dict(get_versions(prefix))
    return result


def main() -> None:
    """Load optional application settings before printing the JSON report."""
    from tendril.utils import log

    log.init(console=sys.stderr)
    if "tendril.config" in sys.modules or find_spec("tendril.config") is not None:
        # Keep startup logging and legacy diagnostics out of the JSON stream.
        with redirect_stdout(sys.stderr):
            from tendril.utils.config import InstanceNotFoundError

            try:
                manager = import_module("tendril.config")
                # Access a core option to initialise lazy managers as well.
                _ = manager.INSTANCE_ROOT
            except InstanceNotFoundError:
                pass
    rich.print_json(data=versions())


if __name__ == "__main__":
    # Configuration plugins register against the canonical module under -m.
    import_module("tendril.utils.versions").main()
