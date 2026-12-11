def test_round_32_public_behavior():
    import fluxslice
    class Sink:
        def __init__(self): self.payloads = []
        def send(self, payload): self.payloads.append(payload)
    sink = Sink(); writer = fluxslice.WriteApi(sink)
    data = bytearray(b'm v=2i'); writer.write(data); data[0] = ord('x')
    writer.write(memoryview(b'n v=3i\n'))
    assert sink.payloads == [b'm v=2i\n', b'n v=3i\n']
