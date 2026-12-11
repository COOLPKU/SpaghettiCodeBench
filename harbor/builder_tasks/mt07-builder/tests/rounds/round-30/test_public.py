def test_round_30_public_behavior():
    import fluxslice
    class Sink:
        def __init__(self): self.payloads = []
        def send(self, payload): self.payloads.append(payload)
    sink = Sink()
    writer = fluxslice.WriteApi(sink)
    writer.write(fluxslice.Point('m').field('v', 2))
    assert sink.payloads == [b'm v=2i\n']
