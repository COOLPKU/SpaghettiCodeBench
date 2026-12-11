def test_round_39_behavior():
    from batchlite import Broker, Handle
    import asyncio
    import pytest
    b=Broker(); b.register('x',lambda:0); b.disable('x')
    with pytest.raises(RuntimeError): b.enqueue('x')
