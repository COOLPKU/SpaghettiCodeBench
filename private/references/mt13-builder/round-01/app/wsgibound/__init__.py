from __future__ import annotations

import json
from urllib.parse import unquote_plus

class Response:
    def __init__(self, body=b"", status=200, headers=None, content_type=None):
        if body is None:
            body = b""
        elif isinstance(body, str):
            pass
        self.body = body
        self.status = int(status)
        self._headers = [(str(name), str(value)) for name, value in (headers or ())]
