"""Exercise the public package without a configured instance."""

import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tendril.utils import versions


def test_sibling_contribution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sibling = tmp_path / "tendril" / "utils"
    sibling.mkdir(parents=True)
    provider = sibling / "core_test_neighbor.py"
    provider.write_text("VALUE = 42\n", encoding="utf-8")
    name = "tendril.utils.core_test_neighbor"
    with monkeypatch.context() as patch:
        patch.syspath_prepend(str(tmp_path))
        try:
            paths = versions.get_namespace_packages("tendril.utils")
            assert paths[name] == (str(provider),)
            assert "tendril.utils.config" in paths
            assert importlib.import_module(name).VALUE == 42
        finally:
            sys.modules.pop(name, None)
    assert name not in versions.get_namespace_package_names("tendril.utils")


def test_standalone_report(tmp_path: Path) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("TENDRIL_")}
    env.update(HOME=str(tmp_path), USERPROFILE=str(tmp_path))
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            f"import sys; sys.path[:] = {sys.path!r}\nfrom tendril.utils.versions import main\nmain()",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    )
    assert isinstance(json.loads(result.stdout)["tendril"], dict)
