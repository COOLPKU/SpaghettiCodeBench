"""Bounded entity/attribute DSL; standard library only."""

from dataclasses import dataclass, field
LEVEL = 13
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
