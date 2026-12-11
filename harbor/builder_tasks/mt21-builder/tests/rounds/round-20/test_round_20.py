def test_round_20_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.set_context(site='local'); assert b.context['site']=='local'
