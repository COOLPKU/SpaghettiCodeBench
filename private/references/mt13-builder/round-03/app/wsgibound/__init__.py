from __future__ import annotations

import json
from urllib.parse import unquote_plus

class Response:
    def __init__(self, body=b"", status=200, headers=None, content_type=None):
        if body is None:
            body = b""
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.body = body
        self.status = int(status)
        self._headers = [(str(name), str(value)) for name, value in (headers or ())]
        if content_type is not None:
            self._headers.append(("Content-Type", content_type))
        if not any(key.lower() == "content-type" for key, _item in self._headers):
            self._headers.append(("Content-Type", "text/plain; charset=utf-8"))

    def as_wsgi(self, start_response):
        headers = list(self._headers)
        headers.append(("Content-Length", str(len(self.body))))
        start_response(str(self.status) + " " + status_text(self.status), headers)
        return [self.body]


def status_text(status):
    if status == 200:
        return "OK"
    return "Unknown"
