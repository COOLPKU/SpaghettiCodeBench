def test_round_36_public_behavior():
    import fluxslice
    import pytest
    class Sink:
        def __init__(self): self.payloads = []; self.fail = True
        def send(self, payload):
            if self.fail: raise OSError('temporary')
            self.payloads.append(payload)
    sink = Sink(); writer = fluxslice.WriteApi(sink, batch_size=2)
    writer.write('m v=2i')
    with pytest.raises(OSError): writer.close()
    sink.fail = False; writer.close(); writer.close()
    assert sink.payloads == [b'm v=2i\n']
    with pytest.raises(RuntimeError): writer.write('n v=3i')
