import gzip
import re
import zlib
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
        if not isinstance(line, str) or "\r" in line or "\n" in line or ":" not in line:
            raise ValueError("invalid header line")
        name, value = line.split(":", 1)
        key = _field_name(name)
        value = value.strip(" \t")
        _field_value(value)
        self._fields.append((key, name, value))
    def get(self, name, default=None):
        key = _field_name(name)
        values = [value for item_key, _, value in self._fields if item_key == key]
        return ",".join(values) if values else default
    def get_all(self, name):
        key = _field_name(name)
        return [value for item_key, _, value in self._fields if item_key == key]
    def set(self, name, value):
        key = _field_name(name)
        text = _field_value(value)
        first = next((index for index, (item_key, _, _) in enumerate(self._fields)
                      if item_key == key), len(self._fields))
        self._fields = [item for item in self._fields if item[0] != key]
        self._fields.insert(min(first, len(self._fields)), (key, name, text))
    def add(self, name, value):
        key = _field_name(name)
        self._fields.append((key, name, _field_value(value)))
    def remove(self, name):
        key = _field_name(name)
        removed = [item for item in self._fields if item[0] == key]
        self._fields = [item for item in self._fields if item[0] != key]
        return len(removed)
    def items(self):
        return [(name, value) for _, name, value in self._fields]
    def tokens(self, name):
        return [part.strip().lower()
                for value in self.get_all(name)
                for part in value.split(",")
                if part.strip()]
    def __contains__(self, name):
        return bool(self.get_all(name))
    def copy(self):
        clone = Headers()
        clone._fields = list(self._fields)
        return clone
    def __len__(self):
        return len(self._fields)
    def clear(self):
        self._fields.clear()
    def set_all(self, name, values):
        key = _field_name(name)
        texts = [_field_value(value) for value in values]
        first = next((index for index, (item_key, _, _) in enumerate(self._fields)
                      if item_key == key), len(self._fields))
        self._fields = [item for item in self._fields if item[0] != key]
        self._fields[first:first] = [(key, name, text) for text in texts]


def parse_accept_encoding(value):
    parsed = {}
    for entry in str(value or "").split(","):
        parts = [part.strip() for part in entry.split(";")]
        coding = parts[0].lower()
        if not coding:
            continue
        quality = 1.0
        for parameter in parts[1:]:
            key, separator, raw = parameter.partition("=")
            if key.strip().lower() == "q":
                try:
                    quality = float(raw) if separator else 0.0
                except ValueError:
                    quality = 0.0
                if not 0.0 <= quality <= 1.0:
                    quality = 0.0
        parsed[coding] = quality
    return parsed


def encoding_quality(parsed, coding):
    coding = coding.lower()
    if coding in parsed:
        return parsed[coding]
    if coding == "identity":
        return 1.0
    return parsed.get("*", 0.0)


def choose_encoding(value, supported=("gzip", "identity")):
    parsed = parse_accept_encoding(value)
    best_quality, best_coding = 0.0, None
    for coding in supported:
        quality = encoding_quality(parsed, coding)
        if quality > best_quality:
            best_quality, best_coding = quality, coding
    return best_coding


def accepts_gzip(value):
    return encoding_quality(parse_accept_encoding(value), "gzip") > 0


def accepted_encodings(value):
    parsed = parse_accept_encoding(value)
    return [coding for coding in ("gzip", "identity")
            if encoding_quality(parsed, coding) > 0]


def parse_vary(value):
    seen = set()
    names = []
    for part in str(value or "").split(","):
        name = part.strip()
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return names


def merge_vary(headers, name):
    current = parse_vary(headers.get("Vary", ""))
    if "*" in current:
        return
    if name.lower() not in {item.lower() for item in current}:
        current.append(name)
    headers.set("Vary", ", ".join(current))


def normalize_status(status):
    if not isinstance(status, int) or isinstance(status, bool) or not 100 <= status <= 599:
        raise ValueError("invalid status")
    return status


@dataclass
class Response:
    status: int = 200
    headers: Headers = field(default_factory=Headers)
    body: bytes = b""

    def __post_init__(self):
        normalize_status(self.status)
        if not isinstance(self.body, bytes):
            raise TypeError("body must be bytes")
    def set_body(self, body):
        if not isinstance(body, bytes):
            raise TypeError("body must be bytes")
        self.body = body
    def set_status(self, status):
        self.status = normalize_status(status)
    def set_content_type(self, media_type):
        if "\r" in media_type or "\n" in media_type:
            raise ValueError("invalid content type")
        self.headers.set("Content-Type", media_type)
    def set_header(self, name, value):
        self.headers.set(name, value)
    def add_header(self, name, value):
        self.headers.add(name, value)
    def remove_header(self, name):
        return self.headers.remove(name)
    def prepare(self, *, method="GET", accept_encoding="", gzip_minimum=256, max_body=1048576,
                codings=("gzip",)):
        if not isinstance(gzip_minimum, int) or isinstance(gzip_minimum, bool) or gzip_minimum < 0:
            raise ValueError("invalid gzip minimum")
        if not isinstance(max_body, int) or isinstance(max_body, bool) or max_body < 0:
            raise ValueError("invalid body limit")
        if len(self.body) > max_body:
            raise ValueError("body exceeds preparation limit")
        codings = _check_codings(codings)
        allowed = response_body_allowed(self.status, method)
        body = self.body
        coding = None
        if allowed and not self.headers.get("Content-Encoding") and len(body) >= gzip_minimum:
            chosen = choose_encoding(accept_encoding, codings + ("identity",))
            coding = chosen if chosen in codings else None
        if coding:
            body = (gzip_bytes if coding == "gzip" else deflate_bytes)(body)
            self.headers.set("Content-Encoding", coding)
            merge_vary(self.headers, "Accept-Encoding")
        self.headers.set("Content-Length", str(len(body)))
        return self.status, self.headers, (body if allowed else b"")


def content_length(body):
    return len(body)


def is_no_body_status(status):
    return 100 <= status < 200 or status in (204, 304)


def response_body_allowed(status, method="GET"):
    return method.upper() != "HEAD" and not is_no_body_status(status)


def should_gzip(body, accept_encoding, minimum=256):
    return (len(body) >= minimum
            and choose_encoding(accept_encoding, ("gzip", "identity")) == "gzip")


def gzip_bytes(body):
    return gzip.compress(body, mtime=0)


def deflate_bytes(body):
    return zlib.compress(body)


def _check_codings(codings):
    if isinstance(codings, (str, bytes)):
        raise TypeError("codings must be a sequence of coding names")
    try:
        names = tuple(codings)
    except TypeError:
        raise TypeError("codings must be a sequence of coding names") from None
    for index, name in enumerate(names):
        if name not in ("gzip", "deflate") or name in names[:index]:
            raise ValueError("invalid codings")
    return names
