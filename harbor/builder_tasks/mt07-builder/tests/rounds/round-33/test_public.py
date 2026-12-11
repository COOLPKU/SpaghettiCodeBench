def test_round_33_public_behavior():
    import fluxslice
    import pytest
    class Sink:
        def __init__(self): self.payloads = []
        def send(self, payload): self.payloads.append(payload)
    sink = Sink()
    assert fluxslice.WriteApi(sink).batch_size == 1
    assert fluxslice.WriteApi(sink, batch_size=2).batch_size == 2
    for invalid in (0, True):
        with pytest.raises(ValueError): fluxslice.WriteApi(sink, batch_size=invalid)
    assert sink.payloads == []
