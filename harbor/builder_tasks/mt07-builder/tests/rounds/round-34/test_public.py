def test_round_34_public_behavior():
    import fluxslice
    class Sink:
        def __init__(self): self.payloads = []
        def send(self, payload): self.payloads.append(payload)
    sink = Sink(); writer = fluxslice.WriteApi(sink, batch_size=2)
    writer.write(fluxslice.Point('m').field('v', 2))
    assert sink.payloads == []
    writer.write('n v=3i')
    assert sink.payloads == [b'm v=2i\nn v=3i\n']
