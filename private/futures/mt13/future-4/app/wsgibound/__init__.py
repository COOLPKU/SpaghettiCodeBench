from __future__ import annotations

import json
from urllib.parse import unquote_plus

class Response:
    def __init__(self, body=b"", status=200, headers=None, content_type=None):
        if body is None:
            body = b""
        elif isinstance(body, str):
            body = body.encode("utf-8")
        elif not isinstance(body, bytes):
            raise TypeError("unsupported response body type: " + type(body).__name__)
        self.body = body
        self.status = int(status)
        self._headers = [(str(name), str(value)) for name, value in (headers or ())]
        if content_type is not None:
            self._headers = [(key, item) for key, item in self._headers if key.lower() != "content-type"]
            self._headers.append(("Content-Type", content_type))
        if not any(key.lower() == "content-type" for key, _item in self._headers):
            self._headers.append(("Content-Type", "text/plain; charset=utf-8"))

    @property
    def headers(self):
        return Headers(self._headers)
    def set_header(self, name, value):
        lowered = str(name).lower()
        self._headers = [(key, item) for key, item in self._headers if key.lower() != lowered]
        self._headers.append((str(name), str(value)))

    def add_header(self, name, value):
        self._headers.append((str(name), str(value)))

    def as_wsgi(self, start_response):
        headers = list(self._headers)
        headers.append(("Content-Length", str(len(self.body))))
        start_response(str(self.status) + " " + status_text(self.status), headers)
        return [self.body]

    @classmethod
    def json(cls, data, status=200, headers=None):
        body = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return cls(body, status=status, headers=headers, content_type="application/json")

    @classmethod
    def redirect(cls, location, status=302):
        return cls(b"", status=status, headers=[("Location", location)])


def status_text(status):
    if status == 200:
        return "OK"
    if status == 201:
        return "Created"
    if status == 204:
        return "No Content"
    if status == 301:
        return "Moved Permanently"
    if status == 302:
        return "Found"
    if status == 304:
        return "Not Modified"
    if status == 400:
        return "Bad Request"
    if status == 404:
        return "Not Found"
    if status == 405:
        return "Method Not Allowed"
    if status == 413:
        return "Payload Too Large"
    if status == 500:
        return "Internal Server Error"
    return "Unknown"


_MISSING = object()


class Headers:
    def __init__(self, pairs=(), split_commas=False):
        self._pairs = [(str(name), str(value)) for name, value in pairs]
        self._split_commas = split_commas
    def _first(self, name):
        lowered = str(name).lower()
        for key, value in self._pairs:
            if key.lower() == lowered:
                return value
        return _MISSING
    def get(self, name, default=None):
        value = self._first(name)
        return default if value is _MISSING else value
    def getlist(self, name):
        lowered = str(name).lower()
        found = []
        for key, value in self._pairs:
            if key.lower() != lowered:
                continue
            if self._split_commas:
                found.extend(item.strip() for item in value.split(",") if item.strip())
            else:
                found.append(value)
        return found
    def __getitem__(self, name):
        value = self._first(name)
        if value is _MISSING:
            raise KeyError(name)
        return value
    def __contains__(self, name):
        return self._first(name) is not _MISSING
    def items(self):
        return list(self._pairs)


class Request:
    def __init__(self, environ, max_body=1048576):
        self.environ = environ
        self.method = str(environ.get("REQUEST_METHOD") or "GET").upper()
        self.path = environ.get("PATH_INFO") or "/"
        self.query = _parse_pairs(environ.get("QUERY_STRING") or "")
        self.headers = Headers(_environ_headers(environ), split_commas=True)
        self.cookies = _parse_cookies(self.headers.get("Cookie", ""))
        self._body = None
        self._form = None
        self.max_body = int(max_body)
        self._json_value = _MISSING
        self.params = dict()
    def _read_body(self):
        if self._body is not None:
            return self._body
        raw_length = self.environ.get("CONTENT_LENGTH") or "0"
        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            raise BadRequest("invalid CONTENT_LENGTH")
        if length < 0:
            raise BadRequest("invalid CONTENT_LENGTH")
        if length > self.max_body:
            raise BadRequest("request body exceeds limit", 413)
        stream = self.environ.get("wsgi.input")
        data = stream.read(length) if stream is not None and length else b""
        if len(data) != length:
            raise BadRequest("request body is shorter than CONTENT_LENGTH")
        self._body = data
        return data

    @property
    def form(self):
        if self._form is None:
            content_type = self.headers.get("Content-Type", "") or ""
            media = content_type.split(";", 1)[0].strip().lower()
            if media == "application/x-www-form-urlencoded":
                self._form = _parse_pairs(self._read_body().decode("latin-1"))
            else:
                self._form = MultiValues()
        return self._form

    def json(self):
        if self._json_value is not _MISSING:
            return self._json_value
        content_type = self.headers.get("Content-Type", "") or ""
        media = content_type.split(";", 1)[0].strip().lower()
        if media != "application/json":
            raise BadRequest("request content type is not application/json")
        data = self._read_body()
        if not data:
            raise BadRequest("request body is empty")
        try:
            value = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise BadRequest("request body is not valid JSON")
        self._json_value = value
        return value

    @property
    def body(self):
        return self._read_body()

    def get_param(self, name, default=None, *, source="query", required=False, type=None, normalize=None, choices=None, aliases=(), casefold=False, minimum=None, maximum=None, validate=None):
        names = (name,) + tuple(aliases)
        if isinstance(aliases, str) or not isinstance(aliases, (list, tuple)):
            raise ValueError("aliases must be a list or tuple of nonempty strings")
        for alias in aliases:
            if not isinstance(alias, str) or not alias:
                raise ValueError("aliases must be a list or tuple of nonempty strings")
        if normalize is not None and not callable(normalize):
            raise ValueError("normalize must be callable")
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError("minimum cannot exceed maximum")
        if validate is not None and not callable(validate):
            raise ValueError("validate must be callable")
        matched = _select_values(self, source, names, casefold)
        if not matched:
            if required:
                raise BadRequest("missing required parameter: " + name)
            return default
        value = matched[0][0]
        if normalize is not None:
            try:
                value = normalize(value)
            except (ValueError, TypeError):
                if required:
                    raise BadRequest("invalid value for parameter: " + name)
                return default
        if type is not None:
            try:
                value = type(value)
            except (ValueError, TypeError):
                if required:
                    raise BadRequest("invalid value for parameter: " + name)
                return default
        if choices is not None and value not in choices:
            if required:
                raise BadRequest("invalid value for parameter: " + name)
            return default
        if minimum is not None and value < minimum:
            if required:
                raise BadRequest("invalid value for parameter: " + name)
            return default
        if maximum is not None and value > maximum:
            if required:
                raise BadRequest("invalid value for parameter: " + name)
            return default
        if validate is not None:
            try:
                accepted = bool(validate(value))
            except (ValueError, TypeError):
                accepted = False
            if not accepted:
                if required:
                    raise BadRequest("invalid value for parameter: " + name)
                return default
        return value

    def get_param_list(self, name, default=None, *, source="query", required=False, min_items=None, max_items=None, type=None, choices=None, aliases=(), casefold=False, normalize=None, unique=False, separator=None, validate=None):
        names = (name,) + tuple(aliases)
        if isinstance(aliases, str) or not isinstance(aliases, (list, tuple)):
            raise ValueError("aliases must be a list or tuple of nonempty strings")
        for alias in aliases:
            if not isinstance(alias, str) or not alias:
                raise ValueError("aliases must be a list or tuple of nonempty strings")
        if min_items is not None and (isinstance(min_items, bool) or not isinstance(min_items, int) or min_items < 0):
            raise ValueError("min_items must be a nonnegative integer")
        if max_items is not None and (isinstance(max_items, bool) or not isinstance(max_items, int) or max_items < 0):
            raise ValueError("max_items must be a nonnegative integer")
        if min_items is not None and max_items is not None and min_items > max_items:
            raise ValueError("min_items cannot exceed max_items")
        if normalize is not None and not callable(normalize):
            raise ValueError("normalize must be callable")
        if separator is not None and (not isinstance(separator, str) or not separator):
            raise ValueError("separator must be a nonempty string")
        if validate is not None and not callable(validate):
            raise ValueError("validate must be callable")
        matched = _select_values(self, source, names, casefold)
        if not matched:
            if required:
                raise BadRequest("missing required parameter: " + name)
            return default
        values = list(matched[0])
        if separator is not None:
            split_values = []
            for raw in values:
                if isinstance(raw, str):
                    split_values.extend(raw.split(separator))
                else:
                    split_values.append(raw)
            values = split_values
        accepted = []
        for raw in values:
            item = raw
            if normalize is not None:
                try:
                    item = normalize(item)
                except (ValueError, TypeError):
                    if required:
                        raise BadRequest("invalid value for parameter: " + name)
                    continue
            if type is not None:
                try:
                    item = type(item)
                except (ValueError, TypeError):
                    if required:
                        raise BadRequest("invalid value for parameter: " + name)
                    continue
            if choices is not None and item not in choices:
                if required:
                    raise BadRequest("invalid value for parameter: " + name)
                continue
            accepted.append(item)
        if unique:
            unique_values = []
            for item in accepted:
                if item not in unique_values:
                    unique_values.append(item)
            accepted = unique_values
        if min_items is not None and len(accepted) < min_items:
            raise BadRequest("too few values for parameter: " + name)
        if max_items is not None and len(accepted) > max_items:
            raise BadRequest("too many values for parameter: " + name)
        if validate is not None:
            try:
                accepted_ok = bool(validate(accepted))
            except (ValueError, TypeError):
                accepted_ok = False
            if not accepted_ok:
                if required:
                    raise BadRequest("invalid value for parameter: " + name)
                return default
        return accepted

    def get_params(self, schema, *, partial=False, unknown="ignore"):
        if unknown not in ("ignore", "raise"):
            raise ValueError("unknown must be 'ignore' or 'raise'")
        if unknown == "raise":
            _reject_unknown(self, schema)
        for field, options in schema.items():
            for key in options:
                if key not in _SCHEMA_KEYS:
                    raise ValueError("unknown schema option: " + str(key))
        result = dict()
        for field, options in schema.items():
            if partial:
                present = _field_present(self, field, options)
                if not present:
                    continue
            if options.get("many"):
                result[field] = self.get_param_list(field, options.get("default"),
                    source=options.get("source", "query"),
                    required=options.get("required", False),
                    min_items=options.get("min_items"),
                    max_items=options.get("max_items"),
                    type=options.get("type"),
                    choices=options.get("choices"),
                    aliases=options.get("aliases", ()),
                    casefold=options.get("casefold", False),
                    normalize=options.get("normalize"),
                    unique=options.get("unique", False),
                    separator=options.get("separator"),
                    validate=options.get("validate"),
                )
            else:
                result[field] = self.get_param(field, options.get("default"),
                    source=options.get("source", "query"),
                    required=options.get("required", False),
                    type=options.get("type"),
                    normalize=options.get("normalize"),
                    choices=options.get("choices"),
                    aliases=options.get("aliases", ()),
                    casefold=options.get("casefold", False),
                    minimum=options.get("minimum"),
                    maximum=options.get("maximum"),
                    validate=options.get("validate"),
                )
        return result

    def bind_params(self, schema, *, partial=False, unknown="ignore", namespace=None):
        result = self.get_params(schema, partial=partial, unknown=unknown)
        if namespace is None:
            self.params = result
        else:
            if not isinstance(namespace, str) or not namespace:
                raise ValueError("namespace must be a non-empty string")
            if namespace in self.params:
                raise ValueError("namespace already bound: " + namespace)
            updated = dict(self.params)
            updated[namespace] = result
            self.params = updated
        return result


class MultiValues:
    def __init__(self, pairs=()):
        self._pairs = tuple((str(key), str(value)) for key, value in pairs)
    def get(self, name, default=None):
        for key, value in self._pairs:
            if key == name:
                return value
        return default
    def getlist(self, name):
        return [value for key, value in self._pairs if key == name]
    def items(self):
        return list(self._pairs)
    def keys(self):
        seen = []
        for key, _value in self._pairs:
            if key not in seen:
                seen.append(key)
        return seen
    def __contains__(self, name):
        return any(key == name for key, _value in self._pairs)
    def __len__(self):
        return len(self._pairs)


def _parse_pairs(text):
    pairs = []
    for part in str(text).split("&"):
        if not part:
            continue
        key, _separator, value = part.partition("=")
        pairs.append((_decode(key), _decode(value)))
    return MultiValues(pairs)


def _decode(text):
    return unquote_plus(text, encoding="utf-8", errors="replace")


def _environ_headers(environ):
    pairs = []
    for key, value in environ.items():
        if key.startswith("HTTP_"):
            pairs.append((key[5:].replace("_", "-").lower(), str(value)))
        elif key in ("CONTENT_TYPE", "CONTENT_LENGTH"):
            pairs.append((key.replace("_", "-").lower(), str(value)))
    return pairs


def _parse_cookies(text):
    pairs = []
    for part in str(text or "").split(";"):
        item = part.strip()
        if not item or "=" not in item:
            continue
        key, _separator, value = item.partition("=")
        key = key.strip()
        if not key:
            continue
        pairs.append((key, value.strip()))
    return MultiValues(pairs)


class BadRequest(Exception):
    def __init__(self, message="bad request", status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def _sources(source):
    if isinstance(source, str):
        sources = (source,)
    elif isinstance(source, (list, tuple)):
        sources = tuple(source)
    else:
        raise ValueError("source must be a string or a sequence of strings")
    if not sources:
        raise ValueError("source sequence must not be empty")
    for name in sources:
        if not isinstance(name, str):
            raise ValueError("source names must be strings")
    return sources


def _multi_lookup(pairs, name, casefold):
    want = str(name)
    lowered = want.lower()
    found = []
    for key, value in pairs.items():
        if casefold:
            if key.lower() == lowered:
                found.append(value)
        elif key == want:
            found.append(value)
    return found


_SOURCE_NAMES = ("query", "form", "json", "header", "cookie")


def _raw_values(request, source, name, casefold):
    if source == "query":
        return _multi_lookup(request.query, name, casefold)
    if source == "form":
        return _multi_lookup(request.form, name, casefold)
    if source == "cookie":
        return _multi_lookup(request.cookies, name, casefold)
    if source == "json":
        data = request.json()
        if not isinstance(data, dict):
            raise BadRequest("JSON body must be an object")
        found = _MISSING
        for key in data:
            if casefold:
                if str(key).lower() == str(name).lower():
                    found = key
                    break
            elif key == name:
                found = key
                break
        if found is _MISSING:
            return []
        value = data[found]
        return list(value) if isinstance(value, list) else [value]
    if source == "header":
        return request.headers.getlist(name)
    raise ValueError("unknown parameter source: " + str(source))


def _select_values(request, source, names, casefold):
    sources = _sources(source)
    for item in sources:
        if item not in _SOURCE_NAMES:
            raise ValueError("unknown parameter source: " + str(item))
    matched = []
    for item in sources:
        for name in names:
            values = _raw_values(request, item, name, casefold)
            if values:
                matched.append(values)
                break
    return matched


_SCHEMA_KEYS = ("default", "many", "required", "type", "choices", "source", "aliases", "casefold", "min_items", "max_items", "unique", "separator", "minimum", "maximum", "validate")


def _field_present(request, field, options):
    names = (field,) + tuple(options.get("aliases", ()))
    return bool(_select_values(request, options.get("source", "query"), names, options.get("casefold", False)))


def _reject_unknown(request, schema):
    declared = []
    checked = []
    for field, options in schema.items():
        declared.append(field)
        declared.extend(options.get("aliases", ()))
        for source in _sources(options.get("source", "query")):
            if source not in checked:
                checked.append(source)
    for source in checked:
        if source == "query":
            keys = request.query.keys()
        elif source == "form":
            keys = request.form.keys()
        elif source == "cookie":
            keys = request.cookies.keys()
        elif source == "json":
            data = request.json()
            if not isinstance(data, dict):
                raise BadRequest("JSON body must be an object")
            keys = [str(key) for key in data]
        else:
            continue
        for key in keys:
            if key not in declared:
                raise BadRequest("unknown parameter: " + str(key))


class Router:
    def __init__(self):
        self._routes = []
        self._after = []
    def after_response(self, hook):
        if not callable(hook):
            raise ValueError("hook must be callable")
        self._after.append(hook)
        return hook
    def _run_after(self, request, response):
        for hook in self._after:
            response = hook(request, response)
            if not isinstance(response, Response):
                raise TypeError("after_response hook must return Response")
        return response
    def add(self, path, endpoint, methods=("GET",)):
        if not isinstance(path, str) or not path.startswith("/"):
            raise ValueError("route path must start with '/': " + str(path))
        normalized = tuple(str(method).upper() for method in methods)
        self._routes.append((path, normalized, endpoint))
        return endpoint
    def dispatch(self, environ, start_response):
        request = Request(environ)
        allowed = []
        for route_path, methods, endpoint in self._routes:
            if route_path != request.path:
                continue
            if request.method in methods:
                _CONTEXT.append(request)
                try:
                    response = endpoint(request)
                    if isinstance(response, Response):
                        response = self._run_after(request, response)
                finally:
                    _CONTEXT.pop()
                if not isinstance(response, Response):
                    raise TypeError("endpoint must return Response")
                return response.as_wsgi(start_response)
            for method in methods:
                if method not in allowed:
                    allowed.append(method)
        if allowed:
            response = Response("Method Not Allowed", status=405, headers=[("Allow", ", ".join(allowed))])
        else:
            response = Response("Not Found", status=404)
        _CONTEXT.append(request)
        try:
            response = self._run_after(request, response)
        finally:
            _CONTEXT.pop()
        return response.as_wsgi(start_response)


_CONTEXT = []


def current_request():
    if not _CONTEXT:
        raise RuntimeError("no active request")
    return _CONTEXT[-1]
