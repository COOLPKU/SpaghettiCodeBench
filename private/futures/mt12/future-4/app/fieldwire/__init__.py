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
    encode_name: str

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
        FieldInfo(
            name=field.name,
            type=field.type,
            default=field.default,
            default_factory=field.default_factory,
            encode_name=_encode_name(cls, field),
        )
        for field in dataclasses.fields(cls)
    )


def fields_dict(obj):
    return {info.name: info for info in fields(obj)}


def _encode_name(cls, field):
    explicit = field.metadata.get("encode_name")
    if explicit is not None:
        if not isinstance(explicit, str) or not explicit:
            raise ValueError("encode_name metadata must be a nonempty string")
        return explicit
    style = getattr(cls, "__fieldwire_rename__", None)
    if style == "camel":
        parts = [part for part in field.name.lstrip("_").split("_") if part]
        if not parts:
            return field.name
        return parts[0] + "".join(part[:1].upper() + part[1:] for part in parts[1:])
    if style == "kebab":
        return field.name.replace("_", "-")
    return field.name


def wire(cls=None, *, rename=None):
    if rename not in (None, "camel", "kebab"):
        raise ValueError(f"unsupported rename style: {rename!r}")

    def decorate(model):
        if not isinstance(model, type) or not dataclasses.is_dataclass(model):
            raise TypeError(f"{model!r} is not a dataclass type")
        model.__fieldwire_rename__ = rename
        return model

    if cls is None:
        return decorate
    return decorate(cls)


def field_by_encode_name(obj, encode_name):
    for info in fields(obj):
        if info.encode_name == encode_name:
            return info
    raise KeyError(encode_name)


def _instance_type(obj):
    if isinstance(obj, type) or not dataclasses.is_dataclass(obj):
        raise TypeError(f"{obj!r} is not a dataclass instance")
    return type(obj)


def asdict_shallow(instance):
    cls = _instance_type(instance)
    return {info.name: getattr(instance, info.name) for info in fields(cls)}


def asdict_encoded_shallow(instance):
    cls = _instance_type(instance)
    return {info.encode_name: getattr(instance, info.name) for info in fields(cls)}


def missing_required(obj, keys, *, encoded=False):
    present = set(keys)
    missing = []
    for info in fields(obj):
        key = info.encode_name if encoded else info.name
        if info.required and key not in present:
            missing.append(info.name)
    return tuple(missing)


def unexpected_fields(obj, keys, *, encoded=False):
    known = {info.encode_name if encoded else info.name for info in fields(obj)}
    return tuple(key for key in keys if key not in known)


def defaulted_fields(obj, keys, *, encoded=False):
    present = set(keys)
    return tuple(
        info.name
        for info in fields(obj)
        if info.has_default
        and (info.encode_name if encoded else info.name) not in present
    )


def from_mapping(obj, mapping, *, encoded=False, strict=False):
    cls = _model_type(obj)
    if not isinstance(mapping, collections.abc.Mapping):
        raise TypeError(f"{mapping!r} is not a mapping")
    infos = fields(cls)
    accepted = {info.encode_name if encoded else info.name for info in infos}
    for info in infos:
        if (
            info.encode_name != info.name
            and info.name in mapping
            and info.encode_name in mapping
        ):
            raise ValueError(f"conflicting keys for field {info.name!r}")
    unknown = tuple(key for key in mapping if key not in accepted)
    if strict and unknown:
        raise ValueError(f"unexpected keys: {', '.join(unknown)}")
    kwargs = {}
    missing = []
    for info in infos:
        key = info.encode_name if encoded else info.name
        if key in mapping:
            kwargs[info.name] = _convert_value(info.type, mapping[key], encoded)
        elif info.required:
            missing.append(info.name)
    if missing:
        raise ValueError(f"missing required fields: {', '.join(missing)}")
    return cls(**kwargs)


def _convert_value(annotation, value, encoded):
    if (
        isinstance(annotation, type)
        and dataclasses.is_dataclass(annotation)
        and isinstance(value, collections.abc.Mapping)
    ):
        return from_mapping(annotation, value, encoded=encoded)
    return value


def asdict(instance):
    cls = _instance_type(instance)
    return {info.name: _plain(getattr(instance, info.name)) for info in fields(cls)}


def _plain(value):
    if isinstance(value, type):
        return value
    if dataclasses.is_dataclass(value):
        return asdict(value)
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, collections.abc.Mapping):
        return {key: _plain(item) for key, item in value.items()}
    return value


def field_paths(obj):
    cls = _model_type(obj)

    def walk(current, prefix, seen):
        paths = []
        for info in dataclasses.fields(current):
            annotation = info.type
            if (
                isinstance(annotation, type)
                and dataclasses.is_dataclass(annotation)
                and annotation not in seen
            ):
                paths.extend(walk(annotation, prefix + info.name + ".", seen | {annotation}))
            else:
                paths.append(prefix + info.name)
        return paths

    return tuple(walk(cls, "", {cls}))


def _split_path(path):
    if not isinstance(path, str):
        raise TypeError(f"{path!r} is not a string path")
    if not path or path.startswith(".") or path.endswith(".") or ".." in path:
        raise ValueError(f"{path!r} is not a valid dotted field path")
    return tuple(path.split("."))


def get_path(instance, path):
    current = instance
    for name in _split_path(path):
        if isinstance(current, type) or not dataclasses.is_dataclass(current):
            raise TypeError(f"cannot traverse into {type(current).__name__}")
        known = {info.name for info in dataclasses.fields(current)}
        if name not in known:
            raise KeyError(name)
        current = getattr(current, name)
    return current


def _replace_path(current, parts, value):
    if isinstance(current, type) or not dataclasses.is_dataclass(current):
        raise TypeError(f"cannot traverse into {type(current).__name__}")
    known = {info.name for info in dataclasses.fields(current)}
    name = parts[0]
    if name not in known:
        raise KeyError(name)
    if len(parts) == 1:
        replacement = value
    else:
        replacement = _replace_path(getattr(current, name), parts[1:], value)
    return dataclasses.replace(current, **{name: replacement})


def replace_path(instance, path, value):
    return _replace_path(instance, _split_path(path), value)


def replace_fields(instance, **changes):
    if isinstance(instance, type) or not dataclasses.is_dataclass(instance):
        raise TypeError(f"{instance!r} is not a dataclass instance")
    known = {info.name for info in dataclasses.fields(instance)}
    for name in changes:
        if name not in known:
            raise KeyError(name)
    return dataclasses.replace(instance, **changes)


def _scalar_schema(annotation):
    if annotation is str:
        return {"type": "string"}
    if annotation is bool:
        return {"type": "boolean"}
    if annotation is int:
        return {"type": "integer"}
    if annotation is float:
        return {"type": "number"}
    if annotation is type(None):
        return {"type": "null"}
    return None


def _type_schema(annotation, definitions, stack):
    schema = _scalar_schema(annotation)
    if schema is not None:
        return schema
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    if origin is typing.Literal:
        return {"enum": list(args)}
    if origin is typing.Union or origin is types.UnionType:
        return {"anyOf": [_type_schema(arg, definitions, stack) for arg in args]}
    if origin is list:
        if len(args) != 1:
            raise ValueError(f"list annotation requires one item type: {annotation!r}")
        return {"type": "array", "items": _type_schema(args[0], definitions, stack)}
    if origin is dict:
        if len(args) != 2:
            raise ValueError(f"dict annotation requires key and value types: {annotation!r}")
        return {
            "type": "object",
            "additionalProperties": _type_schema(args[1], definitions, stack),
        }
    if isinstance(annotation, type) and dataclasses.is_dataclass(annotation):
        name = annotation.__name__
        if annotation in stack:
            definitions.setdefault(name, {})
            return {"$ref": f"#/$defs/{name}"}
        if name not in definitions:
            definitions[name] = _object_definition(annotation, definitions, stack | {annotation})
        return {"$ref": f"#/$defs/{name}"}
    raise ValueError(f"unsupported annotation {annotation!r}")


def _object_definition(cls, definitions, stack):
    properties = {}
    required = []
    for info in fields(cls):
        try:
            properties[info.name] = _type_schema(info.type, definitions, stack)
        except ValueError as exc:
            raise ValueError(f"unsupported field {info.name!r}: {exc}") from None
        if info.required:
            required.append(info.name)
    return {"type": "object", "properties": properties, "required": required}


def json_schema(obj, *, title=None, additional_properties=True):
    cls = _model_type(obj)
    definitions = {cls.__name__: {}}
    definition = _object_definition(cls, definitions, {cls})
    if _contains_ref(definition, cls.__name__):
        definitions[cls.__name__].update(definition)
    else:
        del definitions[cls.__name__]
    schema = {"title": title or cls.__name__, **definition}
    if not additional_properties:
        schema["additionalProperties"] = False
    if definitions:
        schema["$defs"] = definitions
    return schema


def _contains_ref(node, name):
    target = f"#/$defs/{name}"
    if isinstance(node, collections.abc.Mapping):
        return any(
            (key == "$ref" and value == target) or _contains_ref(value, name)
            for key, value in node.items()
        )
    if isinstance(node, list):
        return any(_contains_ref(item, name) for item in node)
    return False


def _split_pointer(pointer, *, allow_empty):
    if not isinstance(pointer, str):
        raise TypeError(f"{pointer!r} is not a string pointer")
    if pointer == "":
        if allow_empty:
            return ()
        raise ValueError("pointer must not be empty")
    if not pointer.startswith("/"):
        raise ValueError(f"{pointer!r} is not a valid JSON pointer")
    return tuple(pointer[1:].split("/"))


def _token(raw):
    if "~" not in raw:
        return raw
    decoded = []
    index = 0
    while index < len(raw):
        char = raw[index]
        if char != "~":
            decoded.append(char)
            index += 1
            continue
        if index + 1 >= len(raw) or raw[index + 1] not in "01":
            raise ValueError(f"invalid pointer escape in {raw!r}")
        decoded.append("~" if raw[index + 1] == "0" else "/")
        index += 2
    return "".join(decoded)


def resolve_pointer(document, pointer):
    current = document
    for raw in _split_pointer(pointer, allow_empty=True):
        token = _token(raw)
        if isinstance(current, collections.abc.Mapping):
            if token not in current:
                raise KeyError(token)
            current = current[token]
        elif isinstance(current, list):
            index = _list_index(token)
            if index >= len(current):
                raise IndexError(token)
            current = current[index]
        else:
            raise TypeError(f"cannot traverse into {type(current).__name__}")
    return current


def _list_index(token):
    if not token or not all("0" <= char <= "9" for char in token):
        raise ValueError(f"{token!r} is not a canonical array index")
    if len(token) > 1 and token[0] == "0":
        raise ValueError(f"{token!r} is not a canonical array index")
    return int(token)


def _set_in(current, tokens, value):
    token = _token(tokens[0])
    if isinstance(current, collections.abc.Mapping):
        if token not in current:
            raise KeyError(token)
        if len(tokens) == 1:
            return {**current, token: value}
        return {**current, token: _set_in(current[token], tokens[1:], value)}
    if isinstance(current, list):
        index = _list_index(token)
        if index >= len(current):
            raise IndexError(token)
        updated = list(current)
        if len(tokens) == 1:
            updated[index] = value
        else:
            updated[index] = _set_in(current[index], tokens[1:], value)
        return updated
    raise TypeError(f"cannot traverse into {type(current).__name__}")


def pointer_set(document, pointer, value):
    tokens = _split_pointer(pointer, allow_empty=False)
    return _set_in(document, tokens, value)


def _add_in(current, tokens, value):
    token = _token(tokens[0])
    if isinstance(current, collections.abc.Mapping):
        updated = dict(current)
        if len(tokens) == 1:
            updated[token] = value
            return updated
        if token not in current:
            raise KeyError(token)
        updated[token] = _add_in(current[token], tokens[1:], value)
        return updated
    if isinstance(current, list):
        updated = list(current)
        if len(tokens) == 1:
            if token == "-":
                index = len(current)
            else:
                index = _list_index(token)
                if index > len(current):
                    raise IndexError(token)
            updated.insert(index, value)
            return updated
        index = _list_index(token)
        if index >= len(current):
            raise IndexError(token)
        updated[index] = _add_in(current[index], tokens[1:], value)
        return updated
    raise TypeError(f"cannot traverse into {type(current).__name__}")


def pointer_add(document, pointer, value):
    tokens = _split_pointer(pointer, allow_empty=False)
    return _add_in(document, tokens, value)


def _remove_in(current, tokens):
    token = _token(tokens[0])
    if isinstance(current, collections.abc.Mapping):
        if token not in current:
            raise KeyError(token)
        updated = dict(current)
        if len(tokens) == 1:
            del updated[token]
            return updated
        updated[token] = _remove_in(current[token], tokens[1:])
        return updated
    if isinstance(current, list):
        index = _list_index(token)
        if index >= len(current):
            raise IndexError(token)
        updated = list(current)
        if len(tokens) == 1:
            del updated[index]
            return updated
        updated[index] = _remove_in(current[index], tokens[1:])
        return updated
    raise TypeError(f"cannot traverse into {type(current).__name__}")


def pointer_remove(document, pointer):
    tokens = _split_pointer(pointer, allow_empty=False)
    return _remove_in(document, tokens)


def pointer_exists(document, pointer):
    try:
        resolve_pointer(document, pointer)
    except (KeyError, IndexError, TypeError, ValueError):
        return False
    return True


def _escape_token(token):
    if not isinstance(token, str):
        raise TypeError(f"{token!r} is not a string pointer token")
    return token.replace("~", "~0").replace("/", "~1")


def pointer_paths(document):
    def walk(node, prefix):
        if isinstance(node, collections.abc.Mapping) and node:
            paths = []
            for key, value in node.items():
                paths.extend(walk(value, prefix + "/" + _escape_token(key)))
            return paths
        if isinstance(node, list) and node:
            paths = []
            for index, value in enumerate(node):
                paths.extend(walk(value, prefix + "/" + str(index)))
            return paths
        return [prefix]

    return tuple(walk(document, ""))


def validate_local_refs(schema):
    dangling = []

    def walk(node):
        if isinstance(node, collections.abc.Mapping):
            ref = node.get("$ref")
            if isinstance(ref, str):
                if not ref.startswith("#"):
                    dangling.append(ref)
                else:
                    try:
                        resolve_pointer(schema, ref[1:])
                    except (KeyError, IndexError, TypeError, ValueError):
                        dangling.append(ref)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(schema)
    return tuple(dangling)


def _annotation_models(annotation):
    found = []
    if isinstance(annotation, type) and dataclasses.is_dataclass(annotation):
        found.append(annotation)
    for argument in typing.get_args(annotation):
        found.extend(_annotation_models(argument))
    return found


def _alias_registry(cls):
    registry = {}

    def visit(model):
        name = model.__name__
        if name in registry:
            return
        infos = fields(model)
        registry[name] = {info.name: info.encode_name for info in infos}
        for info in infos:
            for nested in _annotation_models(info.type):
                visit(nested)

    visit(cls)
    return registry


def schema_leaf_paths(obj):
    cls = _model_type(obj)
    schema = json_schema(cls)
    aliases = _alias_registry(cls)
    paths = []

    def record(path):
        if path not in paths:
            paths.append(path)

    def walk(node, prefix, context, active):
        if not isinstance(node, collections.abc.Mapping):
            record(prefix[:-1] if prefix.endswith(".") else prefix)
            return
        ref = node.get("$ref")
        if isinstance(ref, str):
            if not ref.startswith("#") or ref in active:
                return
            try:
                target = resolve_pointer(schema, ref[1:])
            except (KeyError, IndexError, TypeError, ValueError):
                return
            walk(target, prefix, ref.rsplit("/", 1)[-1], active | {ref})
            return
        branches = node.get("anyOf")
        if isinstance(branches, list):
            concrete = [branch for branch in branches if branch != {"type": "null"}]
            for branch in concrete or branches:
                walk(branch, prefix, context, active)
            return
        properties = node.get("properties")
        if isinstance(properties, collections.abc.Mapping):
            names = aliases.get(context, {})
            for name, sub in properties.items():
                walk(sub, prefix + names.get(name, name) + ".", context, active)
            return
        items = node.get("items")
        if isinstance(items, collections.abc.Mapping):
            walk(items, prefix, context, active)
            return
        additional = node.get("additionalProperties")
        if isinstance(additional, collections.abc.Mapping):
            walk(additional, prefix + "*.", context, active)
            return
        record(prefix[:-1] if prefix.endswith(".") else prefix)

    walk(schema, "", cls.__name__, frozenset())
    return tuple(paths)
