"""Synchronous delivery and explicit, failure-preserving batching."""
from .point import Point
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import urlencode, urlsplit, urlunsplit

class WriteApi:

    def __init__(self, transport, batch_size=1, *, max_line_bytes=None):
        if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size < 1:
            raise ValueError('batch_size must be a positive integer')
        if max_line_bytes is not None and (not isinstance(max_line_bytes, int) or isinstance(max_line_bytes, bool) or max_line_bytes < 1):
            raise ValueError('max_line_bytes must be None or a positive integer')
        self.max_line_bytes = max_line_bytes
        self.batch_size = batch_size
        self.transport = transport
        self._pending = []
        self._closed = False

    def _normalize(self, record):
        if isinstance(record, Point):
            line = record.to_line_protocol()
            payload = line.encode('utf-8')
        elif isinstance(record, str):
            payload = record.encode('utf-8')
        elif isinstance(record, (bytes, bytearray, memoryview)):
            payload = bytes(record)
        else:
            raise TypeError('write accepts Point, str, or bytes-like records')
        framed = payload.rstrip(b'\r\n')
        if self.max_line_bytes is not None and len(framed) > self.max_line_bytes:
            raise ValueError('record exceeds max_line_bytes')
        return framed + b'\n' if framed else b''

    def write(self, record):
        if self._closed:
            raise RuntimeError('writer is closed')
        self._submit(self._normalize(record))

    def _submit(self, payload):
        if not payload:
            return
        if self.batch_size > 1:
            self._pending.append(payload)
            if len(self._pending) >= self.batch_size:
                self.flush()
            return
        self.transport.send(payload)

    def flush(self):
        if self._pending:
            self.transport.send(b''.join(self._pending))
            self._pending.clear()

    def close(self):
        if self._closed:
            return
        self.flush()
        self._closed = True

    def write_points(self, points):
        if self._closed:
            raise RuntimeError('writer is closed')
        points = list(points)
        if any((not isinstance(point, Point) for point in points)):
            raise TypeError('write_points accepts only Points')
        payload = b''.join((self._normalize(point) for point in points))
        if payload:
            self._submit(payload)

class TransportError(Exception):

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status

class _NoRedirect(HTTPRedirectHandler):

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None

class HttpTransport:

    def __init__(self, url, *, bucket=None, org=None, precision=None):
        metadata_mode = any((value is not None for value in (bucket, org, precision)))
        if metadata_mode:
            if bucket is None or org is None or bucket == '' or (org == ''):
                raise ValueError('bucket and org are both required in metadata mode')
            pairs = [('bucket', bucket), ('org', org)]
            if precision is not None:
                pairs.append(('precision', precision))
            parsed = urlsplit(url)
            encoded = urlencode(pairs)
            query = parsed.query + '&' + encoded if parsed.query else encoded
            url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, query, parsed.fragment))
        self.url = url

    def send(self, payload):
        request = Request(self.url, data=payload, method='POST', headers={'Content-Type': 'text/plain; charset=utf-8'})
        try:
            with build_opener(_NoRedirect).open(request, timeout=30) as response:
                if not 200 <= response.status < 300:
                    raise TransportError('HTTP status ' + str(response.status), response.status)
                response.read()
        except HTTPError as exc:
            status = exc.code
            message = 'HTTP status ' + str(status) + ': ' + str(exc.reason)
            exc.close()
            raise TransportError(message, status) from exc
