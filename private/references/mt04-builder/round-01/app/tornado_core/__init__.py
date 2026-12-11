import gzip
import re
from dataclasses import dataclass, field

_TOKEN = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]+$")


def _field_name(name):
    if not isinstance(name, str) or not name or not _TOKEN.fullmatch(name):
        raise ValueError("invalid header name")
    return name.lower()


def _field_value(value):
    text = str(value)
    if any(ord(char) < 32 and char != "\t" or ord(char) == 127 for char in text):
        raise ValueError("invalid header value")
    return text

class Headers:
    def __init__(self, lines=()):
        self._fields = []
        for line in lines:
            self.add_line(line)
    def add_line(self, line):
        name, _, value = line.partition(":")
        key = _field_name(name)
        self._fields.append((key, name, value.strip(" \t")))
    def get(self, name, default=None):
        key = _field_name(name)
        for item_key, _, value in self._fields:
            if item_key == key:
                return value
        return default
