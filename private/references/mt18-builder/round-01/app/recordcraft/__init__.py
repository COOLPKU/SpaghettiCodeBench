from collections.abc import Mapping
from dataclasses import MISSING, fields, is_dataclass

class StructureError(ValueError):

    def __init__(self, message, path=()):
        self.message = message
        self.path = tuple(path)
        super().__init__(message)

def _fail(message, path=()):
    raise StructureError(message, path)

def structure(value, cls):
    aliases = {}
    kwargs = {}
    for field in fields(cls):
        key = aliases.get(field.name, field.name)
        if key not in value:
            raise KeyError(key)
        raw = value[key]
        kwargs[field.name] = raw
    try:
        return cls(**kwargs)
    except TypeError as error:
        _fail(str(error))

def unstructure(instance):
    aliases = {}
    result = {}
    for field in fields(instance):
        value = getattr(instance, field.name)
        result[aliases.get(field.name, field.name)] = value
    return result
