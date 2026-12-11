def test_round_36_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.add_hook('before',lambda h:None); b.clear_hooks('before'); assert not b.hooks['before']
