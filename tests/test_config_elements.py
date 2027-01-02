"""Configuration declarations are evaluated once for each manager binding."""

import json
import logging
import traceback

import pytest

from tendril.utils.config import (
    ConfigConstant,
    ConfigManager,
    ConfigOption,
    ExternalConfigKeyError,
)


class Manager(ConfigManager):
    def _load_configs(self) -> None:
        self._environment_overrides = {}
        self._local_config = {}
        self._instance_config = {}


def test_expression_parser_and_binding() -> None:
    calls: list[str] = []

    def parse(value: str) -> int:
        calls.append(value)
        return len(calls)

    port = ConfigOption("PORT", "tick()", "dynamic", parser=parse)
    path = ConfigConstant("PATH", "os.path.join(ROOT, str(PORT), tick())", "derived")
    for number in (1, 2):
        manager = Manager("fixture", None, [])
        events: list[int] = []

        def tick(events: list[int] = events) -> str:
            events.append(1)
            return str(len(events))

        manager.__dict__["tick"] = tick
        manager.load_elements([ConfigConstant("ROOT", repr("data"), "")], "roots")
        assert manager.ENVIRONMENT_OVERRIDES is not None
        manager.ENVIRONMENT_OVERRIDES["PATH"] = "ignored"
        manager.load_elements([port, path], "section")
        assert manager.PORT == number == port.value
        assert port.raw_value == "1"
        assert path.value == manager.PATH == f"data/{number}/2"
        assert port.doc_render()[3:] == [number, "default"]
        assert manager.doc_render()["section"]["PORT"]["value"] == number
        assert manager.json_render()["section"]["PATH"]["source"] == "hardcoded"
        manager.log_render()
        assert len(calls) == number
        assert len(events) == 2


def test_precedence(monkeypatch: pytest.MonkeyPatch) -> None:
    class External:
        def get(self, key: str) -> str:
            if key == "E":
                raise ExternalConfigKeyError("example", key)
            return "external"

    manager = Manager("fixture", None, [])
    monkeypatch.setattr(manager, "_external_configs", External())
    assert manager.ENVIRONMENT_OVERRIDES is not None
    manager.ENVIRONMENT_OVERRIDES.update(A=False, F="1 + 2")
    assert manager.LOCAL_CONFIG is not None
    manager.LOCAL_CONFIG.update(A="local", B=0)
    assert manager.INSTANCE_CONFIG is not None
    manager.INSTANCE_CONFIG.update(A=1, B=2, C=None)
    manager.load_elements([ConfigOption(k, "3 + 4", "") for k in "ABCDEF"], "order")
    results = manager.json_render()["order"]
    assert [(v["value"], v["source"]) for v in results.values()] == [
        (False, "environment_override"),
        (0, "local_override"),
        (None, "instance_config"),
        ("external", "external_config"),
        (7, "default"),
        ("1 + 2", "environment_override"),
    ]


@pytest.mark.parametrize(
    ("raw", "shown"),
    [
        ("1234567", "[redacted]"),
        ("abcdefgh", "a...h"),
        ("0123456789abcdef", "01...ef"),
        ("a" * 90, "aaaaaaaa...aaaaaaaa"),
        ({"key": "hidden"}, "[redacted]"),
        (12345, "[redacted]"),
        (None, None),
    ],
)
def test_masking(
    raw: object, shown: str | None, caplog: pytest.LogCaptureFixture
) -> None:
    manager = Manager("fixture", None, [])
    option = ConfigOption("SECRET", repr(raw), "Credentials", masked=True)
    manager.load_elements([option], "section")
    assert manager.SECRET == raw
    assert option.masked_value == shown
    assert manager.doc_render()["section"]["SECRET"]["default"] == "[redacted]"
    assert manager.json_render()["section"]["SECRET"]["value"] == shown
    with caplog.at_level(logging.INFO):
        manager.log_render()
    assert str(shown) in caplog.text
    if raw is not None:
        assert str(raw) not in caplog.text + json.dumps(manager.docs)


def test_masked_parser_failure() -> None:
    manager = Manager("fixture", None, [])
    assert manager.ENVIRONMENT_OVERRIDES is not None
    manager.ENVIRONMENT_OVERRIDES["PIN"] = "unprintable"
    option = ConfigOption("PIN", "None", "", parser=int, masked=True)
    with pytest.raises(ValueError, match="PIN") as error:
        manager.load_elements([option])
    assert "unprintable" not in "".join(traceback.format_exception(error.value))
