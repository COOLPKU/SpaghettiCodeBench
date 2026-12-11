import inspect
import importlib
from dataclasses import dataclass
from types import SimpleNamespace

def resolve_operation_id(operation):
    value = getattr(operation, 'operation_id', None)
    if not isinstance(value, str) or not value:
        raise ValueError('operation_id must be a nonempty string')
    return value

def qualify_operation_id(operation):
    value = resolve_operation_id(operation)
    controller = getattr(operation, 'router_controller', None)
    return f'{controller}.{value}' if isinstance(controller, str) and controller and ('.' not in value) else value
