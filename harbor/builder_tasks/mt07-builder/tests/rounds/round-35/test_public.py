def test_round_35_public_behavior():
    import fluxslice
    class Sink:
        def __init__(self): self.payloads = []; self.fail = True
        def send(self, payload):
            if self.fail: raise OSError('temporary')
            self.payloads.append(payload)
    sink = Sink(); writer = fluxslice.WriteApi(sink, batch_size=2)
    writer.write('m v=2i')
    import pytest
    with pytest.raises(OSError): writer.flush()
    sink.fail = False; writer.flush(); writer.flush()
    assert sink.payloads == [b'm v=2i\n']
