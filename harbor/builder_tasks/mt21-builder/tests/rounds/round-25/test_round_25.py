def test_round_25_behavior():
    from batchlite import Broker, Handle
    import asyncio
    import pytest
    b=Broker(); b.register('x',lambda:0); b.register('y',lambda:0); b.set_task_capacity('x',1); b.enqueue('x')
    with pytest.raises(OverflowError): b.enqueue('x')
    assert b.enqueue('y').status=='queued'
