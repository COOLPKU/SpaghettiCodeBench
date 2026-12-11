def test_round_06_behavior():
    from batchlite import Broker, Handle
    import asyncio
    import pytest
    b=Broker(); b.register('x',lambda:0); b.enqueue('x')
    with pytest.raises(RuntimeError): b.unregister('x')
