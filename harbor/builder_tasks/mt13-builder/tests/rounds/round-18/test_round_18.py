def test_body_cached_once():
    import io
    from wsgibound import Request
    class CountingStream(io.BytesIO):
        def __init__(self, data):
            super().__init__(data)
            self.reads = 0
        def read(self, size=-1):
            self.reads += 1
            return super().read(size)
    stream = CountingStream(b"1")
    request = Request({"CONTENT_TYPE": "application/json", "CONTENT_LENGTH": "1", "wsgi.input": stream})
    assert request.body == b"1"
    assert request.body == b"1"
    assert request.json() == 1
    assert stream.reads == 1
