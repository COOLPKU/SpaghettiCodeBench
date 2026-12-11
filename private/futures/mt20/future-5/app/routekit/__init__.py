import inspect
import importlib
from dataclasses import dataclass
from types import SimpleNamespace
from collections.abc import Mapping

def resolve_operation_id(operation):
    value = getattr(operation, 'operation_id', None)
    if not isinstance(value, str) or not value:
        raise ValueError('operation_id must be a nonempty string')
    return value

def qualify_operation_id(operation):
    value = resolve_operation_id(operation)
    controller = getattr(operation, 'router_controller', None)
    return f'{controller}.{value}' if isinstance(controller, str) and controller and ('.' not in value) else value

def split_operation_id(identifier):
    if not isinstance(identifier, str) or '.' not in identifier:
        raise ValueError('operation id must include module and attribute')
    (module, attribute) = identifier.rsplit('.', 1)
    if not module or not attribute:
        raise ValueError('operation id must include module and attribute')
    return (module, attribute)

def module_from_fixtures(name, modules):
    try:
        return modules[name]
    except KeyError:
        raise ModuleNotFoundError(name) from None

def attribute_from_module(module, name):
    try:
        return getattr(module, name)
    except AttributeError:
        raise LookupError(name) from None

def resolve_from_fixtures(operation, modules):
    (module_name, attribute) = split_operation_id(qualify_operation_id(operation))
    return attribute_from_module(module_from_fixtures(module_name, modules), attribute)

def resolve_callable(operation, modules):
    value = resolve_from_fixtures(operation, modules)
    if not callable(value):
        raise TypeError(f'{qualify_operation_id(operation)!r} is not callable')
    return value

def resolve_many(operations, modules):
    return [resolve_callable(operation, modules) for operation in operations]

def resolve_standard_module(name):
    if name not in {'math', 'statistics', 'operator'}:
        raise ModuleNotFoundError(name)
    return importlib.import_module(name)

def resolve_operation(operation, modules=None):
    name = qualify_operation_id(operation)
    (module_name, attribute) = split_operation_id(name)
    module = module_from_fixtures(module_name, modules) if modules is not None and module_name in modules else resolve_standard_module(module_name)
    value = attribute_from_module(module, attribute)
    if not callable(value):
        raise TypeError(f'{name!r} is not callable')
    return value

class OperationRegistry:

    def __init__(self):
        self._operations = {}

    def register(self, operation_id, function):
        if not isinstance(operation_id, str) or not operation_id or (not callable(function)):
            raise ValueError('registration requires an id and callable')
        if operation_id in self._operations:
            raise ValueError(f'duplicate operation id: {operation_id}')
        self._operations[operation_id] = function

    def resolve(self, operation_id):
        try:
            return self._operations[operation_id]
        except KeyError:
            raise LookupError(operation_id) from None

    def operation(self, operation_id):

        def decorate(function):
            self.register(operation_id, function)
            return function
        return decorate

    def register_module(self, module_name, module):
        added = []
        for (name, value) in vars(module).items():
            if not name.startswith('_') and callable(value):
                operation_id = f'{module_name}.{name}'
                self.register(operation_id, value)
                added.append(operation_id)
        return tuple(added)

    @property
    def operation_ids(self):
        return tuple(sorted(self._operations))

    def unregister(self, operation_id):
        try:
            return self._operations.pop(operation_id)
        except KeyError:
            raise LookupError(operation_id) from None

    def resolve_operation(self, operation):
        return self.resolve(qualify_operation_id(operation))

@dataclass(frozen=True)
class Route:
    path: str
    method: str
    operation_id: str
    controller_module: str
    path_parameters: tuple = ()

    def __init__(self, path, method, operation_id, controller_module, path_parameters=()):
        params = tuple(path_parameters)
        if len(params) != len(set(params)):
            raise ValueError('duplicate path parameter')
        if any(('{' + name + '}' not in path for name in params)):
            raise ValueError('declared parameter missing from route path')
        object.__setattr__(self, 'path', path)
        object.__setattr__(self, 'method', method.upper())
        object.__setattr__(self, 'operation_id', operation_id)
        object.__setattr__(self, 'controller_module', controller_module)
        object.__setattr__(self, 'path_parameters', params)

    def to_dict(self):
        return {'path': self.path, 'method': self.method, 'operation_id': self.operation_id, 'controller_module': self.controller_module, 'path_parameters': list(self.path_parameters)}

    @classmethod
    def from_dict(cls, data):
        required = {'path', 'method', 'operation_id', 'controller_module'}
        if not isinstance(data, Mapping):
            raise ValueError('route record must be a mapping')
        keys = set(data)
        if not required <= keys or keys - required - {'path_parameters'}:
            raise ValueError('route record has missing or unknown fields')
        return cls(data['path'], data['method'], data['operation_id'], data['controller_module'], data.get('path_parameters', ()))

class Controller:

    def resolve(self, operation):
        return self.registry.resolve_operation(operation)

    def dispatch(self, route, *, method=None, path=None, query=None, body=None):
        if method is not None and method.upper() != route.method:
            raise LookupError(f'method {method!r} does not match {route.method}')
        identifier = route.operation_id if '.' in route.operation_id else f'{route.controller_module}.{route.operation_id}'
        function = self.registry.resolve(identifier)
        values = bind_parameters(route, path or {}, query, body)
        values = validate_binding(function, values)
        return function(**values)

    def dispatch_response(self, route, **request):
        return self.adapter(self.dispatch(route, **request))

    def add_route(self, route):
        key = (route.path, route.method)
        if key in self._routes:
            raise ValueError(f'duplicate route: {key}')
        self._routes[key] = route
        return route

    def export_routes(self):
        return [route.to_dict() for route in self.routes]

    def load_routes(self, items):
        loaded = [Route.from_dict(item) for item in items]
        seen = set(self._routes)
        for route in loaded:
            key = (route.path, route.method)
            if key in seen:
                raise ValueError(f'duplicate route: {key}')
            seen.add(key)
        for route in loaded:
            self.add_route(route)
        return len(loaded)

    def __init__(self, registry, adapter=None):
        self.registry = registry
        self.adapter = adapt_response if adapter is None else adapter
        self._routes = {}

    def dispatch_request(self, path, method, **request):
        key = (path, method.upper())
        try:
            route = self._routes[key]
        except KeyError:
            raise LookupError(key) from None
        return self.dispatch_response(route, method=method, **request)

    @property
    def routes(self):
        return tuple(sorted(self._routes.values(), key=lambda route: (route.path, route.method)))

def bind_parameters(route, path_values=None, query_values=None, body=None):
    path_values = path_values or {}
    result = dict(query_values or {})
    result.update(body or {})
    result.update({name: path_values[name] for name in route.path_parameters})
    return result

def bind_arguments(function, values):
    signature = inspect.signature(function)
    positional = [parameter.name for parameter in signature.parameters.values() if parameter.kind is inspect.Parameter.POSITIONAL_ONLY]
    args = tuple((values[name] for name in positional if name in values))
    kwargs = {name: value for (name, value) in values.items() if name not in positional}
    signature.bind(*args, **kwargs)
    return (args, kwargs)

def validate_binding(function, values):
    inspect.signature(function).bind(**values)
    return dict(values)

@dataclass(frozen=True)
class Response:
    body: object
    status: int = 200

def adapt_response(result):
    if isinstance(result, Response):
        return result
    if isinstance(result, tuple) and len(result) == 2 and (type(result[1]) is int):
        return Response(result[0], result[1])
    return Response(result)

def qualify_relative(operation_id, module_prefix):
    if not isinstance(module_prefix, str) or not module_prefix:
        raise ValueError('module prefix must be nonempty')
    if operation_id.startswith('.'):
        return module_prefix + operation_id
    return operation_id if '.' in operation_id else module_prefix + '.' + operation_id

def resolve_relative(operation_id, module_prefix, modules):
    name = qualify_relative(operation_id, module_prefix)
    return resolve_callable(SimpleNamespace(operation_id=name), modules)
