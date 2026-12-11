def test_round_38_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda a=0:a); h=b.enqueue('x',a=3); args,kw=b.task_arguments(h); kw['a']=9; assert h.kwargs=={'a':3} and args==()
