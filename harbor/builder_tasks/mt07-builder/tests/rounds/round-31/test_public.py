def test_round_31_public_behavior():
    import fluxslice
    class Sink:
        def __init__(self): self.payloads = []
        def send(self, payload): self.payloads.append(payload)
    sink = Sink(); writer = fluxslice.WriteApi(sink)
    writer.write('m v=2i'); writer.write('n v=3i\n')
    assert sink.payloads == [b'm v=2i\n', b'n v=3i\n']
