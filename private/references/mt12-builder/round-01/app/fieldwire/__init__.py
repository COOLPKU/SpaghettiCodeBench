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


def _model_type(obj):
    if not isinstance(obj, type) or not dataclasses.is_dataclass(obj):
        raise TypeError(f"{obj!r} is not a dataclass type")
    return obj


def fields(obj):
    cls = _model_type(obj)
    return tuple(
        FieldInfo(field.name, field.type, field.default, field.default_factory)
        for field in dataclasses.fields(cls)
    )
