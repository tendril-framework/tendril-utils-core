"""Tendril model bases and a string-compatible HTTP URL."""

from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    GetCoreSchemaHandler,
    GetJsonSchemaHandler,
    HttpUrl,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import core_schema


class TendrilTBase(BaseModel):
    """Shared configuration for Tendril models."""

    model_config = ConfigDict(
        validate_by_name=True,
        arbitrary_types_allowed=True,
        populate_by_name=True,
    )


class TendrilTBaseModel(TendrilTBase):
    """Standard Tendril model."""


class TendrilTORMModel(TendrilTBase):
    """Read fields from object attributes as well as mappings."""

    model_config = ConfigDict(from_attributes=True)


class StrHttpUrl(str):
    """A string validated and normalised by Pydantic only when used as a field or adapter."""

    @classmethod
    def __get_pydantic_core_schema__(
        cls, _source_type: object, _handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        def validate(value: str) -> Self:
            return cls(str(HttpUrl(value)))

        return core_schema.no_info_after_validator_function(
            validate,
            core_schema.str_schema(),
            serialization=core_schema.to_string_ser_schema(),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls, schema: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return {**handler(schema), "type": "string", "format": "uri"}

    def __repr__(self) -> str:
        return f"StrHttpUrl({super().__str__()!r})"
