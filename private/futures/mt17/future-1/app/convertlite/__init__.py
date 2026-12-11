from collections.abc import Generator
from itertools import islice
from typing import get_args, get_origin

# Evaluator-private capability table: each name becomes available at the round
# that publishes it, so every earlier prefix rejects the shape it does not own yet.
_CAPS = {
    'bool': 2, 'float': 3, 'str': 4, 'lenient': 5, 'lossless_int': 6,
    'hook': 7, 'hook_wrap': 8, 'hook_path': 9,
    'list': 10, 'list_from_tuple': 11, 'set': 12, 'tuple': 13, 'fixed_tuple': 14, 'dict': 15,
    'dict_key_path': 16, 'dict_value_path': 17, 'index_path': 18,
    'seq_in_seq': 19, 'dict_in_seq': 20, 'seq_in_map': 21, 'carry_path': 22,
    'generator': 23, 'iterator_input': 24, 'lazy_generator': 25,
    'set_in_seq': 26, 'fixed_tuple_in_seq': 27, 'dict_in_map': 28,
    'hook_nested': 29, 'hook_in_map': 30,
    'set_from_tuple': 31, 'seq_from_iterator': 32,
    'unstructure': 33, 'unstructure_iterator': 34, 'unstructure_map': 35,
    'roundtrip': 36, 'roundtrip_map': 37,
    'unhashable_set': 38, 'unsupported_target': 39,
    'lenient_bool_int': 40, 'roundtrip_set': 41,
}


def _has(name):
    return _LEVEL >= _CAPS[name]

_LEVEL = 41

class ConversionError(ValueError):
    def __init__(self, message, path=()):
        self.path = tuple(path)
        suffix = ''.join(f"[{part!r}]" if isinstance(part, str) else f"[{part}]" for part in self.path)
        super().__init__(f"{message} @ ${suffix}")

class Converter:
    def __init__(self, *, strict=True, max_items=None):
        if max_items is not None and (type(max_items) is not int or max_items < 0):
            raise ValueError('max_items must be None or a non-negative int')
        self.strict, self.max_items, self._hooks = strict, max_items, {}

    def register_structure_hook(self, target, hook):
        self._hooks[target] = hook
        return self

    def structure(self, value, target, *, path=(), parent=None):
        origin, args = get_origin(target), get_args(target)
        if origin is None:
            return self._scalar(value, target, path, parent)
        if origin is dict:
            return self._mapping(value, args, path, parent)
        return self._sequence(value, origin, args, path, parent)

    def _publish(self, name, path):
        if not _has(name):
            raise ConversionError(f'{name} support is not published yet', path)

    def _hook_for(self, target, parent):
        if not _has('hook'):
            return None
        if parent is not None:
            if not _has('hook_nested'):
                return None
            if parent == 'map' and not _has('hook_in_map'):
                return None
        return self._hooks.get(target)

    def _scalar(self, value, target, path, parent):
        if target is object:
            return value
        if target not in (int, float, str, bool):
            if _has('unsupported_target'):
                raise ConversionError(f'unsupported target {target!r}', path)
            raise ConversionError('unsupported target', path)
        if target is bool: self._publish('bool', path)
        if target is float: self._publish('float', path)
        if target is str: self._publish('str', path)
        if not self.strict: self._publish('lenient', path)
        hook = self._hook_for(target, parent)
        if hook is not None:
            if not _has('hook_wrap'):
                return hook(value, target)
            try:
                return hook(value, target)
            except Exception as error:
                raise ConversionError(str(error), path if _has('hook_path') else ()) from error
        try:
            if self.strict:
                if target is bool and type(value) is not bool: raise TypeError('expected bool')
                if target is int and type(value) is not int: raise TypeError('expected int')
                if target is float and type(value) not in (float, int): raise TypeError('expected number')
                if target is str and type(value) is not str: raise TypeError('expected str')
            elif target is int and type(value) is bool and _has('lenient_bool_int'):
                raise TypeError('bool is not an integer')
            result = target(value)
        except (TypeError, ValueError, OverflowError) as error:
            raise ConversionError(str(error), path) from error
        if target is int and type(value) is float and result != value and _has('lossless_int'):
            raise ConversionError('lossy integer conversion', path)
        return result

    def _child(self, path, index):
        return path + (index,) if _has('index_path') else path

    def _drain(self, value):
        # An iterator input is never drawn beyond one item past the limit.
        cap = None if self.max_items is None else self.max_items + 1
        return list(islice(iter(value), cap))

    def _items(self, value, origin, path):
        items = self._raw_items(value, origin, path)
        if self.max_items is not None and len(items) > self.max_items:
            raise ConversionError(f'too many items (limit {self.max_items})', path)
        return items

    def _raw_items(self, value, origin, path):
        if origin is Generator:
            if _has('iterator_input'):
                try:
                    return self._drain(value)
                except TypeError as error:
                    raise ConversionError('expected finite iterable', path) from error
            if not isinstance(value, (list, tuple, set)):
                raise ConversionError('expected finite collection', path)
            return list(value)
        if isinstance(value, list):
            return value
        if isinstance(value, tuple):
            if origin is list: self._publish('list_from_tuple', path)
            if origin is set: self._publish('set_from_tuple', path)
            return value
        if isinstance(value, dict):
            raise ConversionError('expected sequence input', path)
        if _has('seq_from_iterator'):
            try:
                return self._drain(value)
            except TypeError as error:
                raise ConversionError('expected finite iterable', path) from error
        raise ConversionError('expected finite collection', path)

    def _sequence(self, value, origin, args, path, parent):
        fixed = origin is tuple and len(args) > 1 and args[-1] is not Ellipsis
        if origin is Generator: self._publish('generator', path)
        elif origin is list: self._publish('list' if parent is None else ('seq_in_seq' if parent == 'seq' else 'seq_in_map'), path)
        elif origin is set: self._publish('set' if parent is None else ('set_in_seq' if parent == 'seq' else 'seq_in_map'), path)
        elif fixed: self._publish('fixed_tuple' if parent is None else 'fixed_tuple_in_seq', path)
        else: self._publish('tuple' if parent is None else 'seq_in_seq', path)
        inner = path if _has('carry_path') else ()
        items = self._items(value, origin, path)
        if fixed:
            if len(items) != len(args):
                raise ConversionError('tuple length mismatch', path)
            return tuple(self.structure(item, typ, path=self._child(inner, index), parent='seq')
                         for index, (item, typ) in enumerate(zip(items, args)))
        item_type = args[0] if args else object
        if origin is Generator:
            if not _has('lazy_generator'):
                return iter([self.structure(item, item_type, path=self._child(inner, index), parent='seq')
                             for index, item in enumerate(items)])
            return (self.structure(item, item_type, path=self._child(inner, index), parent='seq')
                    for index, item in enumerate(items))
        converted = [self.structure(item, item_type, path=self._child(inner, index), parent='seq')
                     for index, item in enumerate(items)]
        if origin is tuple:
            return tuple(converted)
        if origin is set:
            try:
                return set(converted)
            except TypeError as error:
                if not _has('unhashable_set'):
                    raise
                raise ConversionError('unhashable set item', path) from error
        return converted

    def _mapping(self, value, args, path, parent):
        self._publish('dict' if parent is None else ('dict_in_seq' if parent == 'seq' else 'dict_in_map'), path)
        if not isinstance(value, dict):
            raise ConversionError('expected dict', path)
        if self.max_items is not None and len(value) > self.max_items:
            raise ConversionError(f'too many items (limit {self.max_items})', path)
        key_type, item_type = args if args else (object, object)
        inner = path if _has('carry_path') else ()
        result = {}
        for key, item in value.items():
            key_path = inner + (key,) if _has('dict_key_path') else inner
            converted_key = self.structure(key, key_type, path=key_path, parent='map')
            value_path = inner + (converted_key,) if _has('dict_value_path') else key_path
            result[converted_key] = self.structure(item, item_type, path=value_path, parent='map')
        return result

    def unstructure(self, value):
        if not _has('unstructure'):
            raise ConversionError('unstructure is not published yet')
        if isinstance(value, dict):
            if not _has('unstructure_map'):
                raise ConversionError('mapping unstructure is not published yet')
            return {self.unstructure(key): self.unstructure(item) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [self.unstructure(item) for item in value]
        if hasattr(value, '__next__'):
            if not _has('unstructure_iterator'):
                raise ConversionError('iterator unstructure is not published yet')
            return [self.unstructure(item) for item in value]
        return value

    def roundtrip(self, value, target):
        if not _has('roundtrip'):
            raise ConversionError('roundtrip is not published yet')
        origin = get_origin(target)
        if origin is dict and not _has('roundtrip_map'):
            raise ConversionError('roundtrip supports list targets only')
        if origin in (set, tuple) and not _has('roundtrip_set'):
            raise ConversionError('roundtrip supports list and dict targets only')
        return self.unstructure(self.structure(value, target))
