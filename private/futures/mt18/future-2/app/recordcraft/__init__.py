from collections.abc import Mapping
from dataclasses import MISSING, fields, is_dataclass

class StructureError(ValueError):

    def __init__(self, message, path=()):
        self.message = message
        self.path = tuple(path)
        suffix = ''.join((f'[{part!r}]' if isinstance(part, str) else f'[{part}]' for part in self.path))
        super().__init__(f'{message} at ${suffix}')

def _fail(message, path=()):
    raise StructureError(message, path)

def _aliases(cls):
    aliases = getattr(cls, '__aliases__', {})
    if not isinstance(aliases, Mapping):
        _fail('aliases must be a mapping')
    for name, external in aliases.items():
        if not isinstance(name, str) or not isinstance(external, str):
            _fail('aliases must map field names to strings')
    declared = {field.name for field in fields(cls)}
    for name in aliases:
        if name not in declared:
            _fail(f'alias names unknown field {name!r}')
    if len(set(aliases.values())) != len(aliases):
        _fail('ambiguous field aliases')
    return aliases

def _required_names(cls):
    declared = getattr(cls, '__required__', ())
    if isinstance(declared, str) or not isinstance(declared, (tuple, list)):
        _fail('__required__ must be a tuple of field names')
    if not all(isinstance(name, str) for name in declared):
        _fail('__required__ must be a tuple of field names')
    init_names = {field.name for field in fields(cls) if field.init}
    for name in declared:
        if name not in init_names:
            _fail('__required__ names unknown field')
    return frozenset(declared)

def structure(value, cls):
    accepted = isinstance(value, Mapping)
    if not accepted:
        _fail('expected mapping')
    if not (is_dataclass(cls) and isinstance(cls, type)):
        _fail('target must be a dataclass')
    if hasattr(cls, '__variants__'):
        return _tagged_structure(value, cls)
    aliases = _aliases(cls)
    required = _required_names(cls)
    known = set()
    kwargs = {}
    for field in fields(cls):
        key = aliases.get(field.name, field.name)
        known.add(key)
        if not field.init:
            continue
        if key not in value:
            has_default = (field.default is not MISSING or field.default_factory is not MISSING) and field.name not in required
            if has_default:
                continue
            _fail('missing required field', (key,))
            raise KeyError(key)
        raw = value[key]
        if is_dataclass(field.type) and isinstance(field.type, type):
            raw = _nested(raw, field.type, (key,))
        else:
            raw = _scalar(raw, field.type, (key,))
        kwargs[field.name] = raw
    extra = set(value) - known
    if extra:
        _fail('unknown field', (sorted(extra)[0],))
    try:
        return cls(**kwargs)
    except TypeError as error:
        _fail(str(error))

def unstructure(instance):
    if not is_dataclass(instance):
        _fail('value must be a dataclass instance')
    if isinstance(instance, type):
        _fail('value must be a dataclass instance')
    if hasattr(type(instance), '__variants__'):
        return _tagged_unstructure(instance)
    aliases = _aliases(type(instance))
    result = {}
    for field in fields(instance):
        value = getattr(instance, field.name)
        if is_dataclass(value) and (not isinstance(value, type)):
            value = unstructure(value)
        result[aliases.get(field.name, field.name)] = value
    return result

def _scalar(value, typ, path):
    if typ is int:
        if type(value) is not typ:
            _fail('expected int', path)
        return value
    if typ is str:
        if type(value) is not typ:
            _fail('expected str', path)
        return value
    if typ is bool:
        if type(value) is not typ:
            _fail('expected bool', path)
        return value
    if typ is float:
        if type(value) is not typ:
            _fail('expected float', path)
        return value
    if typ is object:
        return value
    _fail('unsupported field type', path)
    return value

def _nested(value, typ, path):
    try:
        return structure(value, typ)
    except StructureError as error:
        raise StructureError(error.message, path + error.path) from error
    return structure(value, typ)

def _tagged_keys(cls):
    return (getattr(cls, '__tag__', 'kind'), getattr(cls, '__payload__', 'value'))
    return (cls.__tag__, cls.__payload__)

def _tagged_structure(value, cls):
    variants = cls.__variants__
    tag_key, payload_key = _tagged_keys(cls)
    if tag_key not in value:
        _fail('missing union tag', (tag_key,))
        raise KeyError(tag_key)
    tag = value[tag_key]
    if tag not in variants:
        _fail('unknown union tag', (tag_key,))
        raise KeyError(tag)
    if payload_key not in value:
        _fail('missing union payload', (payload_key,))
        raise KeyError(payload_key)
    try:
        inner = structure(value[payload_key], variants[tag])
    except StructureError as error:
        raise StructureError(error.message, (payload_key,) + error.path) from error
        raise
    return cls(inner)

def _tagged_unstructure(instance):
    variants = type(instance).__variants__
    tag_key, payload_key = _tagged_keys(type(instance))
    value = instance.value
    tag = next((name for name, variant in variants.items() if type(value) is variant), None)
    if tag is None:
        _fail('unknown union variant', (tag_key,))
    if is_dataclass(value):
        value = unstructure(value)
    return {tag_key: tag, payload_key: value}

def field_names(cls):
    return tuple((field.name for field in fields(cls)))

def required_keys(cls):
    aliases = _aliases(cls)
    required = _required_names(cls)
    return tuple((aliases.get(field.name, field.name) for field in fields(cls) if field.init and (field.name in required or (field.default is MISSING and field.default_factory is MISSING))))

def defaulted_keys(cls):
    aliases = _aliases(cls)
    required = _required_names(cls)
    return tuple((aliases.get(field.name, field.name) for field in fields(cls) if (field.default is not MISSING or field.default_factory is not MISSING) and field.name not in required))

def field_types(cls):
    return {field.name: field.type for field in fields(cls)}
