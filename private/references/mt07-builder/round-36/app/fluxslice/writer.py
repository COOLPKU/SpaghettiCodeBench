"""Synchronous delivery and explicit, failure-preserving batching."""
from .point import Point

class WriteApi:

    def __init__(self, transport, batch_size=1):
        if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size < 1:
            raise ValueError('batch_size must be a positive integer')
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
        return payload.rstrip(b'\r\n') + b'\n' if payload.rstrip(b'\r\n') else b''

    def write(self, record):
        if self._closed:
            raise RuntimeError('writer is closed')
        payload = self._normalize(record)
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
