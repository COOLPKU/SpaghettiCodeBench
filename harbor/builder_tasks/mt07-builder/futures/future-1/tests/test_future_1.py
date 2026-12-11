"""Future 1: WriteApi max_line_bytes enforced by every write path."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

import fluxslice
from fluxslice import Point, TransportError, WriteApi


class Transport:
    def __init__(self, failures=0):
        self.sent = []
        self.failures = failures

    def send(self, payload):
        if self.failures:
            self.failures -= 1
            raise TransportError('boom', 503)
        self.sent.append(payload)


def body(transport):
    return b''.join(transport.sent)


def point(value, key='v'):
    return Point('m').field(key, value)


# 'm v=2i' is 6 bytes, 'm v=22i' is 7 bytes.
FITS = {
    'point': lambda: point(2),
    'str': lambda: 'm v=2i',
    'str-newline': lambda: 'm v=2i\n',
    'bytes': lambda: b'm v=2i',
    'bytearray': lambda: bytearray(b'm v=2i'),
    'memoryview': lambda: memoryview(b'm v=2i'),
}
TOO_BIG = {
    'point': lambda: point(22),
    'str': lambda: 'm v=22i',
    'str-crlf': lambda: 'm v=22i\r\n',
    'bytes': lambda: b'm v=22i',
    'bytearray': lambda: bytearray(b'm v=22i'),
    'memoryview': lambda: memoryview(b'm v=22i'),
}


@pytest.mark.parametrize('batch_size', [1, 2])
@pytest.mark.parametrize('name', sorted(FITS))
def test_record_at_the_limit_is_accepted_and_delivered_unchanged(name, batch_size):
    transport = Transport()
    writer = WriteApi(transport, batch_size=batch_size, max_line_bytes=6)
    writer.write(FITS[name]())
    writer.flush()
    assert body(transport) == b'm v=2i\n'


@pytest.mark.parametrize('batch_size', [1, 2])
@pytest.mark.parametrize('name', sorted(TOO_BIG))
def test_record_over_the_limit_is_rejected_without_effect(name, batch_size):
    transport = Transport()
    writer = WriteApi(transport, batch_size=batch_size, max_line_bytes=6)
    with pytest.raises(ValueError):
        writer.write(TOO_BIG[name]())
    writer.flush()
    writer.close()
    assert transport.sent == []


def test_size_counts_utf8_bytes_not_characters():
    transport = Transport()
    writer = WriteApi(transport, max_line_bytes=7)
    with pytest.raises(ValueError):
        writer.write('mé v=1i')  # 7 characters, 8 bytes
    with pytest.raises(ValueError):
        writer.write('mé v=1i'.encode('utf-8'))
    assert transport.sent == []
    WriteApi(transport, max_line_bytes=8).write('mé v=1i')
    assert transport.sent == ['mé v=1i\n'.encode('utf-8')]


def test_rejected_record_keeps_queued_records_and_threshold_accounting():
    transport = Transport()
    writer = WriteApi(transport, batch_size=3, max_line_bytes=6)
    writer.write(point(1))
    with pytest.raises(ValueError):
        writer.write(point(11))
    assert transport.sent == []
    writer.write('m v=3i')
    assert transport.sent == []
    with pytest.raises(ValueError):
        writer.write(b'm v=444i')
    writer.write(bytearray(b'm v=5i'))
    assert body(transport) == b'm v=1i\nm v=3i\nm v=5i\n'
    assert len(transport.sent) == 1


def test_rejected_record_leaves_queue_available_for_flush_and_close():
    transport = Transport()
    writer = WriteApi(transport, batch_size=4, max_line_bytes=6)
    writer.write(point(1))
    with pytest.raises(ValueError):
        writer.write(point(11))
    writer.flush()
    assert body(transport) == b'm v=1i\n'
    writer.write(point(2))
    with pytest.raises(ValueError):
        writer.write('m v=22i')
    writer.close()
    assert body(transport) == b'm v=1i\nm v=2i\n'
    writer.close()
    assert body(transport) == b'm v=1i\nm v=2i\n'


@pytest.mark.parametrize('batch_size', [1, 3])
def test_write_points_checks_each_point_not_the_combined_payload(batch_size):
    transport = Transport()
    writer = WriteApi(transport, batch_size=batch_size, max_line_bytes=6)
    writer.write_points([point(1), point(2), point(3), point(4)])
    writer.flush()
    assert body(transport) == b'm v=1i\nm v=2i\nm v=3i\nm v=4i\n'


@pytest.mark.parametrize('batch_size', [1, 3])
@pytest.mark.parametrize('bad_index', [0, 1, 2])
def test_write_points_with_one_oversized_point_sends_and_queues_nothing(bad_index, batch_size):
    transport = Transport()
    writer = WriteApi(transport, batch_size=batch_size, max_line_bytes=6)
    writer.write(point(9))
    points = [point(1), point(2), point(3)]
    points[bad_index] = point(100)
    with pytest.raises(ValueError):
        writer.write_points(iter(points))
    writer.flush()
    writer.close()
    assert body(transport) == b'm v=9i\n'


def test_write_points_empty_and_fieldless_points_are_not_too_large():
    transport = Transport()
    writer = WriteApi(transport, max_line_bytes=1)
    writer.write_points([])
    writer.write_points([Point('measurement-without-fields')])
    writer.write('')
    writer.write(Point('measurement-without-fields'))
    assert transport.sent == []


def test_check_order_is_closed_then_type_then_size():
    transport = Transport()
    writer = WriteApi(transport, max_line_bytes=6)
    with pytest.raises(TypeError):
        writer.write(12345678901234567890)
    with pytest.raises(TypeError):
        writer.write_points([point(100), 'm v=1i'])
    with pytest.raises(TypeError):
        writer.write_points([point(100), 5])
    with pytest.raises(ValueError):
        writer.write_points([point(100), point(1)])
    writer.close()
    with pytest.raises(RuntimeError):
        writer.write(point(100))
    with pytest.raises(RuntimeError):
        writer.write_points([point(100)])
    assert transport.sent == []


@pytest.mark.parametrize('limit', [0, -1, 1.5, 6.0, '6', True, False, [6], object()])
def test_invalid_limit_is_rejected_before_any_io(limit):
    transport = Transport()
    with pytest.raises(ValueError):
        WriteApi(transport, max_line_bytes=limit)
    with pytest.raises(ValueError):
        WriteApi(transport, batch_size=2, max_line_bytes=limit)
    assert transport.sent == []


def test_default_and_explicit_none_mean_no_limit():
    huge = 'm v="' + 'x' * 5000 + '"'
    for kwargs in ({}, {'max_line_bytes': None}):
        transport = Transport()
        writer = WriteApi(transport, **kwargs)
        writer.write(huge)
        writer.write_points([Point('m').field('s', 'y' * 5000)])
        assert len(body(transport)) > 10000


@pytest.mark.parametrize('limit', [None, 1000])
def test_published_writer_behavior_is_unchanged_under_a_generous_limit(limit):
    transport = Transport()
    writer = WriteApi(transport, max_line_bytes=limit)
    writer.write(point(2))
    writer.write('m v=3i\n')
    writer.write(bytearray(b'm v=4i'))
    assert transport.sent == [b'm v=2i\n', b'm v=3i\n', b'm v=4i\n']
    with pytest.raises(TypeError):
        writer.write(5)
    with pytest.raises(ValueError):
        WriteApi(transport, batch_size=0, max_line_bytes=limit)

    transport = Transport(failures=1)
    writer = WriteApi(transport, batch_size=2, max_line_bytes=limit)
    writer.write(point(1))
    with pytest.raises(TransportError):
        writer.flush()
    assert transport.sent == []
    writer.flush()
    writer.close()
    writer.close()
    with pytest.raises(RuntimeError):
        writer.write(point(3))
    assert body(transport) == b'm v=1i\n'


def test_failed_close_is_retryable_and_oversized_records_never_join_the_retry():
    transport = Transport(failures=1)
    writer = WriteApi(transport, batch_size=3, max_line_bytes=6)
    writer.write(point(1))
    with pytest.raises(ValueError):
        writer.write(point(100))
    with pytest.raises(TransportError):
        writer.close()
    writer.close()
    assert body(transport) == b'm v=1i\n'


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers['Content-Length'])
        self.server.bodies.append(self.rfile.read(length))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


@pytest.mark.parametrize('batch_size', [1, 2])
def test_limit_over_real_loopback_transport(batch_size):
    server = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
    server.bodies = []
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        url = 'http://127.0.0.1:%d/write' % server.server_port
        writer = WriteApi(fluxslice.HttpTransport(url), batch_size=batch_size, max_line_bytes=6)
        writer.write_points([point(1), point(2)])
        with pytest.raises(ValueError):
            writer.write_points([point(3), point(300)])
        with pytest.raises(ValueError):
            writer.write(b'm v=33i')
        writer.write(point(4))
        writer.close()
        assert b''.join(server.bodies) == b'm v=1i\nm v=2i\nm v=4i\n'
        with pytest.raises(RuntimeError):
            writer.write(point(5))
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
