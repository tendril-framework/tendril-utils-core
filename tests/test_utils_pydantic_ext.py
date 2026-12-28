from urllib.parse import urlparse

import pytest
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from tendril.utils.pydantic_ext import (
    StrHttpUrl,
    TendrilTBase,
    TendrilTBaseModel,
    TendrilTORMModel,
)

# ---------------------------------------------------------------------
#  Base model configuration behavior
# ---------------------------------------------------------------------


def test_tendril_base_model_config_consistency() -> None:
    """Ensure that TendrilTBase sets expected model_config flags."""
    assert TendrilTBase.model_config["validate_by_name"] is True
    assert TendrilTBase.model_config["arbitrary_types_allowed"] is True
    assert TendrilTBase.model_config["populate_by_name"] is True


def test_tendril_orm_model_extends_base_config() -> None:
    """Verify that ORM model extends base configuration and enables from_attributes."""
    base_config = TendrilTBase.model_config
    orm_config = TendrilTORMModel.model_config

    for key, val in base_config.items():
        assert key in orm_config
        assert orm_config.get(key) == val

    assert orm_config["from_attributes"] is True


def test_tendril_base_model_inheritance_behavior() -> None:
    """Ensure subclasses of TendrilTBase inherit configuration."""

    class Example(TendrilTBase):
        a: int

    example = Example(a=1)
    assert example.a == 1
    assert "populate_by_name" in Example.model_config


# ---------------------------------------------------------------------
#  StrHttpUrl validation and behavior
# ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        "https://example.com",
        "http://127.0.0.1",
        "https://sub.domain.tld/path?query=1",
    ],
)
def test_str_http_url_valid_inputs(value: str) -> None:
    """Ensure valid URLs pass validation and result in StrHttpUrl instances."""
    validated = StrHttpUrl(value)
    assert isinstance(validated, StrHttpUrl)
    assert str(validated) == value
    assert repr(validated).startswith("StrHttpUrl(")
    assert (
        "example" in repr(validated)
        or "127.0.0.1" in repr(validated)
        or "sub.domain.tld" in repr(validated)
    )


@pytest.mark.parametrize(
    "value",
    [
        "https://example.com/",
        "http://127.0.0.1/",
        "https://sub.domain.tld/path?query=1",
    ],
)
def test_str_http_url_valid_via_adapter(value: str) -> None:
    ta = TypeAdapter(StrHttpUrl)
    v = ta.validate_python(value)
    assert isinstance(v, str)
    assert urlparse(v) == urlparse(value)


@pytest.mark.parametrize(
    "invalid",
    [
        "not a url",
        "example.com",  # missing scheme
        "ftp://example.com",  # not http/https
        "http//missing-colon.com",
        "",
        1234,
    ],
)
def test_str_http_url_invalid_via_adapter(invalid: object) -> None:
    ta = TypeAdapter(StrHttpUrl)
    with pytest.raises(ValidationError):
        ta.validate_python(invalid)


def test_str_http_url_json_schema_structure() -> None:
    schema = TypeAdapter(StrHttpUrl).json_schema()
    assert schema["type"] == "string"
    assert schema["format"] == "uri"


def test_str_http_url_validation_through_model() -> None:
    """Ensure StrHttpUrl works as a Pydantic field inside a model."""

    class Model(TendrilTBaseModel):
        picture: StrHttpUrl

    model = Model.model_validate({"picture": "https://example.org/avatar.png"})
    assert isinstance(model.picture, StrHttpUrl)
    assert str(model.picture) == "https://example.org/avatar.png"

    # Invalid URL should raise
    with pytest.raises(ValidationError):
        Model.model_validate({"picture": "invalid_url"})


def test_str_http_url_accepts_itself() -> None:
    """Ensure passing an existing StrHttpUrl doesn’t double-validate or break."""
    s = StrHttpUrl("https://good.example")
    again = StrHttpUrl(s)
    assert again == s
    assert isinstance(again, StrHttpUrl)


# ---------------------------------------------------------------------
#  Integration: ORM + StrHttpUrl
# ---------------------------------------------------------------------


def test_orm_model_with_strhttpurl_field() -> None:
    """Ensure ORM model with StrHttpUrl field supports from_attributes=True."""

    class Dummy:
        def __init__(self) -> None:
            self.picture = "https://example.com/x.png"

    class ORMModel(TendrilTORMModel):
        picture: StrHttpUrl

    # using from_attributes
    obj = Dummy()
    instance = ORMModel.model_validate(obj)
    assert isinstance(instance.picture, StrHttpUrl)
    assert str(instance.picture) == "https://example.com/x.png"


def test_direct_construction_preserves_unvalidated_text() -> None:
    value = StrHttpUrl("not a URL")
    assert value == "not a URL"
    with pytest.raises(ValidationError):
        TypeAdapter(StrHttpUrl).validate_python(value)


def test_plain_model_round_trip() -> None:
    class Link(BaseModel):
        url: StrHttpUrl

    link = Link.model_validate({"url": "https://example.org"})
    assert isinstance(link.url, StrHttpUrl)
    assert link.url == "https://example.org/"
    assert link.model_dump(mode="json") == {"url": "https://example.org/"}
    assert Link.model_validate_json(link.model_dump_json()) == link
    assert Link.model_json_schema()["properties"]["url"]["format"] == "uri"


def test_field_name_and_alias() -> None:
    class Record(TendrilTBaseModel):
        label: str = Field(alias="displayName")

    assert Record.model_validate({"label": "A"}) == Record.model_validate(
        {"displayName": "A"}
    )
