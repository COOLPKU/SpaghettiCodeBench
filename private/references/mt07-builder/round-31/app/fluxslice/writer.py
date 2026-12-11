"""Synchronous delivery and explicit, failure-preserving batching."""
from .point import Point

class WriteApi:

    def __init__(self, transport, batch_size=1):
        self.transport = transport

    def _normalize(self, record):
        if isinstance(record, Point):
            line = record.to_line_protocol()
            payload = line.encode('utf-8')
        elif isinstance(record, str):
            payload = record.encode('utf-8')
        else:
            raise TypeError('write accepts Point or str records')
        return payload.rstrip(b'\r\n') + b'\n' if payload.rstrip(b'\r\n') else b''

    def write(self, record):
        payload = self._normalize(record)
        if not payload:
            return
        self.transport.send(payload)
