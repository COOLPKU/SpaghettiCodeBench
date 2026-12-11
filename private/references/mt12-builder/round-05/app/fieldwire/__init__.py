"""Standard-library dataclass wire-model toolkit."""
from __future__ import annotations

import collections.abc
import dataclasses
import types
import typing

@dataclasses.dataclass(frozen=True)
class FieldInfo:
    name: str
    type: object
    default: object
    default_factory: object

    @property
    def required(self) -> bool:
        return (
            self.default is dataclasses.MISSING
            and self.default_factory is dataclasses.MISSING
        )

    @property
    def has_default(self) -> bool:
        return not self.required


def _model_type(obj):
    cls = obj if isinstance(obj, type) else type(obj)
    if not isinstance(cls, type) or not dataclasses.is_dataclass(cls):
        raise TypeError(f"{obj!r} is not a dataclass type or instance")
    return cls


def fields(obj):
    cls = _model_type(obj)
    return tuple(
        FieldInfo(field.name, field.type, field.default, field.default_factory)
        for field in dataclasses.fields(cls)
    )


def fields_dict(obj):
    return {info.name: info for info in fields(obj)}
