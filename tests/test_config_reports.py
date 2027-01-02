"""Multiple plugins may contribute settings under one diagnostic heading."""

import pytest

from tendril.utils.config import ConfigConstant, ConfigManager


class ReportManager(ConfigManager):
    def _load_configs(self) -> None:
        pass


@pytest.mark.parametrize("heading", ["", "Service"])
def test_shared_heading(heading: str) -> None:
    manager = ReportManager("demo", None, [])
    manager.load_elements([ConfigConstant("A", "1", "First")], doc=heading)
    manager.load_elements([ConfigConstant("B", "2", "Second")], doc="Other")
    manager.load_elements([ConfigConstant("C", "3", "Third")], doc=heading)
    for report in (manager.json_render(), manager.doc_render()):
        assert list(report[heading]) == ["A", "C"]
        assert report[heading]["A"]["value"] == 1
        assert report[heading]["C"]["value"] == 3
        assert list(report["Other"]) == ["B"]
