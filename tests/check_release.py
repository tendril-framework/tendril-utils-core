"""Check a built pure Python distribution before a tagged release."""

import os
import re
import tarfile
import tomllib
from configparser import ConfigParser
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile


def check_release(tag: str, directory: Path) -> None:
    if not re.fullmatch(
        r"v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", tag
    ):
        raise SystemExit("Expected vX.Y.Z")
    (wheel,) = directory.glob("*.whl")
    (source,) = directory.glob("*.tar.gz")
    with ZipFile(wheel) as archive:
        paths = archive.namelist()
        (metadata,) = [p for p in paths if p.endswith(".dist-info/METADATA")]
        wheel_info = archive.read(metadata)
        modules = {
            f"tendril/utils/{name}.py"
            for name in (
                "asyncif",
                "colors",
                "config",
                "log",
                "pydantic_ext",
                "versions",
            )
        }
        shipped = {
            path
            for path in paths
            if path.startswith("tendril/") and not path.endswith("/")
        }
        if shipped != modules or any(
            not archive.read(path).strip() for path in modules
        ):
            raise SystemExit("Unexpected namespace contents or missing core module")
        (entry_points,) = [
            p for p in paths if p.endswith(".dist-info/entry_points.txt")
        ]
        config = ConfigParser()
        config.read_string(archive.read(entry_points).decode())
        if (
            config["console_scripts"]["tendril-versions"]
            != "tendril.utils.versions:main"
        ):
            raise SystemExit("Incorrect tendril-versions entry point")
    with tarfile.open(source) as tree:
        (info,) = [
            p for p in tree.getnames() if p.count("/") == 1 and p.endswith("/PKG-INFO")
        ]
        root = info.split("/")[0]
        required = {
            "LICENSE",
            "README.rst",
            "CHANGELOG.md",
            "docs/conf.py",
            "docs/index.rst",
            "pyproject.toml",
            "tox.ini",
            "tests/check_release.py",
        }
        required.update(f"src/{path}" for path in modules)
        missing = {f"{root}/{path}" for path in required}.difference(tree.getnames())
        if missing:
            raise SystemExit(f"Missing from sdist: {sorted(missing)}")
        stream = tree.extractfile(info)
        if stream is None:
            raise SystemExit("Missing sdist metadata")
        source_info = stream.read()
    name = tomllib.loads(Path("pyproject.toml").read_text("utf-8"))["project"]["name"]
    for data in (source_info, wheel_info):
        record = BytesParser().parsebytes(data)
        if record["Name"] != name or record["Version"] != tag[1:]:
            raise SystemExit("Distribution name or version does not match release")


if __name__ == "__main__":
    check_release(os.environ["GITHUB_REF_NAME"], Path("dist"))
