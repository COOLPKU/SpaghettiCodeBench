"""Bounded entity/attribute DSL; standard library only."""

from dataclasses import dataclass, field
from pathlib import Path
LEVEL = 41
@dataclass
class Token:
    kind: str
    value: str
    start: int = 0
    end: int = 0


@dataclass
class Attribute:
    name: str
    type: str
    default: object = None
    target: object = None
    start: int = 0
    end: int = 0


@dataclass
class Entity:
    name: str
    attributes: list = field(default_factory=list)
    start: int = 0
    end: int = 0


@dataclass
class Model:
    entities: list = field(default_factory=list)
    source_name: str = "<string>"


def _token(kind, value, start, end):
    return Token(kind, value, start if LEVEL >= 3 else 0, end if LEVEL >= 4 else 0)


def _error(message, source, offset):
    if LEVEL >= 40:
        line = source.count("\n", 0, offset) + 1
        column = offset - source.rfind("\n", 0, offset)
        return "%s at line %d, column %d" % (message, line, column)
    return "%s at offset %d" % (message, offset)
def tokenize(source):
    if LEVEL >= 14 and not isinstance(source, str):
        raise TypeError("source must be a string")
    tokens = []
    index = 0
    size = len(source)
    while index < size:
        char = source[index]
        if char in " \t\n\r":
            if char == "\r" and LEVEL < 39:
                raise ValueError("carriage return is not supported")
            if LEVEL < 10 and char != " ":
                tokens.append(_token("WS", char, index, index + 1))
            index += 1
            continue
        if char == "#":
            if LEVEL >= 11:
                while index < size and source[index] != "\n":
                    index += 1
                continue
        elif char == '"' and LEVEL >= 8:
            cursor = index + 1
            buffer = []
            while cursor < size and source[cursor] != '"':
                if source[cursor] == "\\" and LEVEL >= 9:
                    buffer.append(source[cursor:cursor + 2])
                    cursor += 2
                    continue
                buffer.append(source[cursor])
                cursor += 1
            raw = "".join(buffer)
            if cursor >= size:
                if LEVEL >= 13:
                    raise ValueError(_error("unterminated string", source, index))
                tokens.append(_token("STRING", raw, index, cursor))
                index = cursor
                continue
            if LEVEL >= 9:
                raw = raw.encode("utf-8").decode("unicode_escape")
            tokens.append(_token("STRING", raw, index, cursor + 1))
            index = cursor + 1
            continue
        elif char.isdigit() and LEVEL >= 18:
            cursor = index + 1
            while cursor < size and source[cursor].isdigit():
                cursor += 1
            tokens.append(_token("NUMBER", source[index:cursor], index, cursor))
            index = cursor
            continue
        elif char.isalpha() or (char == "_" and LEVEL >= 5):
            cursor = index + 1
            while cursor < size:
                current = source[cursor]
                if current.isalpha():
                    cursor += 1
                elif current == "_" and LEVEL >= 5:
                    cursor += 1
                elif current.isdigit() and LEVEL >= 6:
                    cursor += 1
                else:
                    break
            tokens.append(_token("IDENT", source[index:cursor], index, cursor))
            index = cursor
            continue
        elif char in "{}" and LEVEL >= 2:
            tokens.append(_token(char, char, index, index + 1))
            index += 1
            continue
        elif char in ":;" and LEVEL >= 7:
            tokens.append(_token(char, char, index, index + 1))
            index += 1
            continue
        elif char == "=" and LEVEL >= 8:
            tokens.append(_token("=", char, index, index + 1))
            index += 1
            continue
        elif char in "<>" and LEVEL >= 32:
            tokens.append(_token(char, char, index, index + 1))
            index += 1
            continue
        if LEVEL >= 12:
            raise ValueError(_error("invalid character %r" % char, source, index))
        tokens.append(_token("IDENT", char, index, index + 1))
        index += 1
    return tuple(tokens)
def _default(token, source):
    if token.kind == "STRING":
        if LEVEL >= 20:
            return token.value
        raise ValueError(_error("string defaults are not supported", source, token.start))
    if token.value in ("true", "false"):
        if LEVEL >= 19:
            return token.value == "true"
        raise ValueError(_error("boolean defaults are not supported", source, token.start))
    if token.value.isdigit() and LEVEL >= 18:
        return int(token.value)
    raise ValueError(_error("unsupported default value %r" % token.value, source, token.start))
def parse(source, source_name="<string>"):
    tokens = tokenize(source)
    if not tokens:
        if LEVEL >= 31:
            return Model([], source_name if LEVEL >= 25 else "<string>")
        raise ValueError(_error("empty input", source, 0))
    cursor = 0

    def take(expected=None):
        nonlocal cursor
        if cursor >= len(tokens):
            raise ValueError(_error("unexpected end of input", source, len(source)))
        token = tokens[cursor]
        if expected is not None and token.value != expected:
            raise ValueError(_error("expected %r, found %r" % (expected, token.value), source, token.start))
        cursor += 1
        return token

    model = Model([], source_name if LEVEL >= 25 else "<string>")
    seen_entities = set()
    while cursor < len(tokens):
        if tokens[cursor].value != "entity":
            if LEVEL >= 30:
                raise ValueError(_error("trailing input %r" % tokens[cursor].value, source, tokens[cursor].start))
            break
        first = take("entity")
        if cursor >= len(tokens):
            raise ValueError(_error("expected an entity name", source, len(source)))
        name_token = tokens[cursor]
        if name_token.kind != "IDENT" and LEVEL >= 29:
            raise ValueError(_error("expected an entity name", source, name_token.start))
        cursor += 1
        if name_token.value in seen_entities and LEVEL >= 26:
            raise ValueError(_error("duplicate entity %r" % name_token.value, source, name_token.start))
        seen_entities.add(name_token.value)
        entity = Entity(name_token.value)
        if LEVEL >= 23:
            entity.start = first.start
        if LEVEL >= 16 and cursor < len(tokens) and tokens[cursor].value == "{":
            take("{")
            seen_attributes = set()
            while cursor < len(tokens) and tokens[cursor].value != "}":
                if LEVEL < 17:
                    raise ValueError(_error("attributes are not supported", source, tokens[cursor].start))
                attribute_name = take()
                take(":")
                type_token = take()
                target = None
                last = type_token
                if type_token.value == "ref" and LEVEL >= 32:
                    take("<")
                    target = take().value
                    last = take(">")
                default = None
                if cursor < len(tokens) and tokens[cursor].value == "=":
                    take("=")
                    default = _default(take(), source)
                    last = tokens[cursor - 1]
                if cursor < len(tokens) and tokens[cursor].value == ";":
                    last = take(";")
                if attribute_name.value in seen_attributes and LEVEL >= 27:
                    raise ValueError(_error("duplicate attribute %r" % attribute_name.value, source, attribute_name.start))
                seen_attributes.add(attribute_name.value)
                if LEVEL >= 28 and type_token.value not in ("text", "int", "bool", "ref"):
                    raise ValueError(_error("unsupported type %r" % type_token.value, source, type_token.start))
                attribute = Attribute(attribute_name.value, type_token.value, default, target)
                if LEVEL >= 24:
                    attribute.start = attribute_name.start
                    attribute.end = last.end
                entity.attributes.append(attribute)
                if LEVEL < 21 and cursor < len(tokens) and tokens[cursor].value != "}":
                    raise ValueError(_error("multiple attributes are not supported", source, tokens[cursor].start))
            close = take("}")
            if LEVEL >= 23:
                entity.end = close.end
        if LEVEL < 22 and entity.attributes and cursor < len(tokens):
            raise ValueError(_error("multiple attributed entities are not supported", source, tokens[cursor].start))
        model.entities.append(entity)
    return model
def resolve(model):
    declared = {entity.name: entity for entity in model.entities}
    for entity in model.entities:
        for attribute in entity.attributes:
            if isinstance(attribute.target, str):
                if attribute.target in declared:
                    attribute.target = declared[attribute.target]
                elif LEVEL >= 34:
                    raise ValueError("unresolved reference %r" % attribute.target)
    return model
def walk(model):
    for entity in model.entities:
        yield entity
        if LEVEL >= 36:
            for attribute in entity.attributes:
                yield attribute
def to_dict(model):
    entities = []
    for entity in model.entities:
        attributes = []
        for attribute in entity.attributes:
            item = {
                "name": attribute.name,
                "type": attribute.type,
                "default": attribute.default,
                "target": attribute.target.name if isinstance(attribute.target, Entity) else attribute.target,
            }
            if LEVEL >= 38:
                item["span"] = [attribute.start, attribute.end]
            attributes.append(item)
        record = {"name": entity.name, "attributes": attributes}
        if LEVEL >= 38:
            record["span"] = [entity.start, entity.end]
        entities.append(record)
    return {"source_name": model.source_name, "entities": entities}
def from_dict(data):
    if not isinstance(data, dict):
        raise TypeError("from_dict expects a dict")
    model = Model([], data.get("source_name", "<string>"))
    seen_entities = set()
    for record in data.get("entities", []):
        if not isinstance(record, dict):
            raise TypeError("entity record must be a dict")
        name = record.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("expected an entity name")
        if name in seen_entities:
            raise ValueError("duplicate entity %r" % name)
        seen_entities.add(name)
        start, end = record.get("span", (0, 0))
        entity = Entity(name, [], start, end)
        seen_attributes = set()
        for item in record.get("attributes", []):
            if not isinstance(item, dict):
                raise TypeError("attribute record must be a dict")
            attribute_name = item.get("name")
            if not isinstance(attribute_name, str) or not attribute_name:
                raise ValueError("expected an attribute name")
            if attribute_name in seen_attributes:
                raise ValueError("duplicate attribute %r" % attribute_name)
            seen_attributes.add(attribute_name)
            if item.get("type") not in ("text", "int", "bool", "ref"):
                raise ValueError("unsupported type %r" % (item.get("type"),))
            start, end = item.get("span", (0, 0))
            entity.attributes.append(Attribute(attribute_name, item["type"], item.get("default"), item.get("target"), start, end))
        model.entities.append(entity)
    return model
def parse_path(path):
    location = Path(path)
    return parse(location.read_text(encoding="utf-8"), str(location))
