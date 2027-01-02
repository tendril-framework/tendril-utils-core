"""Exercise the installed YAML reader, JSON sources and diagnostic surfaces."""

import json
import logging
from pathlib import Path
from unittest.mock import patch

import pytest
from tendril.utils.files import yml

from tendril.utils.config import (
    ConfigExternalSources,
    ConfigManager,
    ConfigOption,
    ExternalConfigFormatError,
    ExternalConfigKeyError,
    ExternalConfigMissingError,
    install_config,
)


def source(path: Path, **mapping: str) -> dict[str, object]:
    return {"format": "json", "path": str(path), "keymap": mapping}


def write(path: Path, *entries: dict[str, object]) -> Path:
    path.write_text(json.dumps(entries))
    return path


class FixtureManager(ConfigManager):
    def _load_configs(self) -> None:
        install_config(self, "machine")


@pytest.fixture
def manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("TENDRIL_INSTANCE_ROOT", str(tmp_path))
    return tmp_path / "external_configs.yaml"


def test_required_only_controls_absence(manifest: Path) -> None:
    file = manifest.parent / "shared.json"
    entry = source(file, TAGS="tags")
    sources = ConfigExternalSources(write(manifest, entry))
    with pytest.raises(ExternalConfigKeyError):
        sources.get("TAGS")
    write(manifest, dict(entry, required=True))
    with pytest.raises(ExternalConfigMissingError) as exc:
        FixtureManager("fixture", None, [])
    assert exc.value.source == str(file)
    file.write_text("invalid")
    write(manifest, entry)
    with pytest.raises(json.JSONDecodeError):
        ConfigExternalSources(manifest)


def test_first_present_and_option_default(manifest: Path) -> None:
    a = manifest.parent / "a.json"
    b = manifest.parent / "b.json"
    fields = {
        "NULL": None,
        "FALSE": False,
        "ZERO": 0,
        "EMPTY": "",
        "ITEMS": [],
        "OBJ": {},
    }
    a.write_text(json.dumps({"line": fields}))
    b.write_text(json.dumps({"backup": "second"}))
    mapping = {k: f"line:{k}" for k in fields}
    mapping.update(LEAF="line:absent", MID="absent:x", SCALAR="line:ZERO:x")
    write(
        manifest,
        dict(source(a, **mapping), required=True),
        source(b, **dict.fromkeys([*mapping, "OTHER"], "backup")),
    )
    manager = FixtureManager("fixture", None, [])
    manager.load_elements(
        [ConfigOption(k, "'fallback'", "") for k in [*mapping, "OTHER", "LAST"]],
        "values",
    )
    for name, value in fields.items():
        result = getattr(manager, name)
        assert result == value and type(result) is type(value)
    for name in ("LEAF", "MID", "SCALAR", "OTHER"):
        assert getattr(manager, name) == "second"
    assert manager.LAST == "fallback"
    assert manager.json_render()["values"]["NULL"]["source"] == "external_config"


@pytest.mark.parametrize("base", [False, True])
def test_fragment_order(manifest: Path, base: bool) -> None:
    folder = manifest.with_suffix(".d")
    folder.mkdir()
    for name in ["20", "10", "base"]:
        if name == "base" and not base:
            continue
        file = manifest.parent / f"{name}.json"
        file.write_text(json.dumps({"name": name}))
        dest = manifest if name == "base" else folder / f"{name}.yaml"
        write(dest, source(file, CHOICE="name", **{f"FROM_{name}": "name"}))
    manager = FixtureManager("fixture", None, [])
    assert manager.EXTERNAL_CONFIG is not None
    assert manager.EXTERNAL_CONFIG.get("CHOICE") == ("base" if base else "10")
    assert manager.EXTERNAL_CONFIG.get("FROM_20") == "20"


def test_shared_tag_list(
    manifest: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    file = manifest.parent / "lab.json"
    tags = {f"tag-{i}": {"address": i, "flags": [True, None]} for i in range(5231)}
    file.write_text(json.dumps({"plc": {"tags": tags}}))
    monkeypatch.setenv("LAB_FILE", str(file))
    write(
        manifest,
        source(file, DOC="", TAGS="plc:tags"),
        source(Path("$LAB_FILE"), COPY="plc:tags", FLAGS="plc:tags:tag-0:flags"),
    )
    with patch("json.load", wraps=json.load) as read:
        manager = FixtureManager("fixture", None, [])
        assert read.call_count == 1
    with patch(
        "json.dumps", side_effect=AssertionError("serialized a summary")
    ) as dump:
        manager.load_elements(
            [
                ConfigOption("TAGS", "None", "", summarize=True),
                ConfigOption("FLAGS", "None", "", summarize=True),
                ConfigOption("COPY", "None", "", summarize=True, masked=True),
            ],
            "machine",
        )
    dump.assert_not_called()
    assert manager.TAGS == tags
    assert manager.EXTERNAL_CONFIG is not None
    document = manager.EXTERNAL_CONFIG.get("DOC")
    assert isinstance(document, dict)
    assert manager.TAGS is manager.COPY is document["plc"]["tags"]
    assert manager.FLAGS == [True, None]
    assert manager.doc_render()["machine"]["TAGS"]["value"] == "<dict: 5231 entries>"
    assert manager.json_render()["machine"]["FLAGS"]["value"] == "<list: 2 items>"
    assert manager.json_render()["machine"]["COPY"]["value"] == "[redacted]"
    with caplog.at_level(logging.INFO):
        manager.log_render()
    assert "<dict: 5231 entries>" in caplog.text
    assert "tag-0" not in caplog.text + json.dumps(manager.docs)


def test_invalid_declarations(manifest: Path) -> None:
    entry = source(manifest.parent / "missing", K="a")
    with pytest.raises(ExternalConfigFormatError) as exc:
        ConfigExternalSources(write(manifest, dict(entry, format="unknown")))
    assert exc.value.filetype == "unknown"
    for bad in (dict(entry, required="false"), dict(entry, keymap={"K": None})):
        with pytest.raises(ValueError):
            ConfigExternalSources(write(manifest, bad))


def test_empty_directory_is_optional(manifest: Path) -> None:
    manifest.with_suffix(".d").mkdir()
    assert FixtureManager("fixture", None, []).EXTERNAL_CONFIG is None


def test_root_list_and_lifetime(manifest: Path) -> None:
    file = manifest.parent / "tags.json"
    write(manifest, source(file, TAGS=""))
    file.write_text('[{"tag": 1}]')
    first = ConfigExternalSources(manifest)
    file.write_text('[{"tag": 2}]')
    assert first.get("TAGS") == [{"tag": 1}]
    assert ConfigExternalSources(manifest).get("TAGS") == [{"tag": 2}]


def test_empty_nested_directory_is_optional(manifest: Path) -> None:
    (manifest.with_suffix(".d") / "empty.d").mkdir(parents=True)
    assert FixtureManager("fixture", None, []).EXTERNAL_CONFIG is None


def test_obsolete_directory_without_base(manifest: Path) -> None:
    Path(f"{manifest}.d").mkdir()
    with pytest.raises(yml.YamlReaderError, match="Move fragments"):
        FixtureManager("fixture", None, [])


def test_read_error_is_not_absence(manifest: Path) -> None:
    with (
        patch.object(yml, "load", side_effect=FileNotFoundError("lost fragment")),
        pytest.raises(FileNotFoundError, match="lost fragment"),
    ):
        FixtureManager("fixture", None, [])


def test_present_null_manifest_is_invalid(manifest: Path) -> None:
    manifest.write_text("null\n", encoding="utf-8")
    with pytest.raises(ValueError, match="expected a list"):
        FixtureManager("fixture", None, [])
