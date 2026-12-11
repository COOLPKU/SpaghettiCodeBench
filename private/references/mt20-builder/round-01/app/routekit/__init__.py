import inspect
import importlib
from dataclasses import dataclass
from types import SimpleNamespace

def resolve_operation_id(operation):
    value = getattr(operation, 'operation_id', None)
    if not isinstance(value, str) or not value:
        raise ValueError('operation_id must be a nonempty string')
    return value
