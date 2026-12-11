"""Future-4 checks: cancel_running ends an in-flight call inside every execution path."""

import asyncio

import pytest


async def _wait(event):
    await asyncio.wait_for(event.wait(), 5)


def _build(phase):
    """Broker with a blocking 'slow' call; the block is in the body or in a before hook."""
    from batchlite import Broker

    b = Broker()
    started = asyncio.Event()
    log = []
    seen_after = []

    async def forever():
        await asyncio.Event().wait()

    async def slow_body():
        log.append('body-start')
        started.set()
        try:
            await forever()
        finally:
            log.append('body-finally')

    def quick(v):
        return v

    async def gate(h):
        if h.task_name == 'slow':
            log.append('hook-start')
            started.set()
            try:
                await forever()
            finally:
                log.append('hook-finally')

    def after(h):
        seen_after.append((h.task_name, h.status, dict(b.current_context()).get('task_id')))

    def body_after_gate():
        log.append('body-ran')
        return 'never'

    b.register('slow', slow_body if phase == 'body' else body_after_gate)
    b.register('quick', quick)
    if phase == 'before-hook':
        b.add_hook('before', gate)
    b.add_hook('after', after)
    return b, started, log, seen_after


@pytest.mark.parametrize('phase', ['body', 'before-hook'])
@pytest.mark.parametrize('runner', ['run_one', 'drain', 'run_until', 'close_and_drain'])
def test_cancel_running_in_every_runner(runner, phase):
    async def go():
        b, started, log, seen_after = _build(phase)
        slow = b.enqueue('slow')
        n1 = b.enqueue('quick', 1)
        n2 = b.enqueue('quick', 2)
        if runner == 'run_one':
            work = b.run_one()
        elif runner == 'drain':
            work = b.drain()
        elif runner == 'run_until':
            work = b.run_until(n1)
        else:
            work = b.close_and_drain()
        job = asyncio.create_task(work)
        await _wait(started)
        assert slow.status == 'running' and b.task_status(slow) == 'running'
        assert b.queued() == (n1, n2) and b.cancel(slow) is False
        assert b.cancel_running(slow) is True
        assert b.cancel_running(slow) is False
        res = await asyncio.wait_for(job, 5)

        assert slow.status == 'cancelled' and b.task_status(slow) == 'cancelled'
        assert b.exception(slow) is None
        if phase == 'body':
            assert log == ['body-start', 'body-finally']
        else:
            assert log == ['hook-start', 'hook-finally'], 'the body must not run after an interrupted hook'
        assert seen_after[0] == ('slow', 'cancelled', slow.id)
        assert b.current_context() == {}
        assert tuple(b.completed()) == tuple(h for h in (n1, n2) if h.status == 'succeeded')
        assert b.failures() == ()
        assert b.cancel(slow) is False and b.cancel_running(slow) is False
        assert slow.id in b.task_ids() and b.call_count() == 3
        if runner == 'run_one':
            assert res is slow
            assert b.queued() == (n1, n2) and b.run_count() == 1
            assert await b.run_one() is n1 and n1.result() == 1
        elif runner == 'drain':
            assert res == [slow, n1, n2]
            assert b.run_count() == 3 and b.pending_count() == 0
        elif runner == 'run_until':
            assert res is n1 and n1.result() == 1
            assert b.queued() == (n2,) and b.run_count() == 2
        else:
            assert res == [slow, n1, n2] and b.is_closed()
            assert b.run_count() == 3 and b.pending_count() == 0
        if runner in ('drain', 'close_and_drain'):
            assert [h.status for h in (slow, n1, n2)] == ['cancelled', 'succeeded', 'succeeded']
            assert [n for n, _, _ in seen_after] == ['slow', 'quick', 'quick']

    asyncio.run(go())


def test_cancel_running_is_false_for_everything_that_is_not_in_flight():
    from batchlite import Broker

    async def go():
        b = Broker()
        verdicts = []

        def boom():
            raise ValueError('x')

        def probe(h):
            verdicts.append((h.status, b.cancel_running(h)))

        b.register('ok', lambda: 'v')
        b.register('bad', boom)
        b.add_hook('after', probe)
        queued = b.enqueue('ok')
        assert b.cancel_running(queued) is False and queued.status == 'queued'
        assert b.queued() == (queued,)
        good = await b.run_one()
        assert good is queued and good.status == 'succeeded'
        bad = b.enqueue('bad')
        await b.run_one()
        assert verdicts == [('succeeded', False), ('failed', False)]
        assert good.status == 'succeeded' and good.result() == 'v'
        assert bad.status == 'failed' and isinstance(b.exception(bad), ValueError)
        for h in (good, bad):
            assert b.cancel_running(h) is False
        gone = b.enqueue('ok')
        assert b.cancel(gone) is True
        assert b.cancel_running(gone) is False and gone.status == 'cancelled'
        assert b.run_count() == 2 and tuple(b.completed()) == (good, bad) and b.failures() == (bad,)

    asyncio.run(go())


def test_only_the_targeted_running_call_is_interrupted():
    from batchlite import Broker

    async def go():
        b = Broker()
        entered = {}
        release = asyncio.Event()

        async def work(tag):
            entered[tag].set()
            await release.wait()
            return tag

        b.register('work', work)
        for tag in ('one', 'two'):
            entered[tag] = asyncio.Event()
        h1 = b.enqueue('work', 'one')
        h2 = b.enqueue('work', 'two')
        h3 = b.enqueue('work', 'three')
        entered['three'] = asyncio.Event()
        t1 = asyncio.create_task(b.run_one())
        await _wait(entered['one'])
        t2 = asyncio.create_task(b.run_one())
        await _wait(entered['two'])
        assert (h1.status, h2.status, h3.status) == ('running', 'running', 'queued')
        assert b.cancel_running(h1) is True
        assert await asyncio.wait_for(t1, 5) is h1
        assert h1.status == 'cancelled' and h2.status == 'running' and not t2.done()
        assert b.queued() == (h3,)
        release.set()
        assert await asyncio.wait_for(t2, 5) is h2
        assert h2.status == 'succeeded' and h2.result() == 'two'
        assert b.queued() == (h3,) and b.run_count() == 2
        assert b.cancel_running(h3) is False and h3.status == 'queued'
        assert list(await b.drain()) == [h3] and h3.result() == 'three'
        assert tuple(b.completed()) == (h2, h3)

    asyncio.run(go())


def test_after_hook_errors_and_task_errors_keep_their_canonical_behavior():
    from batchlite import Broker

    async def go():
        b = Broker()
        started = asyncio.Event()

        async def slow():
            started.set()
            await asyncio.Event().wait()

        def explode(h):
            raise KeyError('after hook failed')

        b.register('slow', slow)
        b.register('bad', lambda: 1 / 0)
        b.add_hook('after', explode)
        h = b.enqueue('slow')
        job = asyncio.create_task(b.run_one())
        await _wait(started)
        assert b.cancel_running(h) is True
        with pytest.raises(KeyError):
            await asyncio.wait_for(job, 5)
        assert h.status == 'cancelled' and b.current_context() == {}
        assert b.run_count() == 1 and tuple(b.completed()) == ()
        b.clear_hooks('after')
        bad = b.enqueue('bad')
        assert await b.run_one() is bad
        assert bad.status == 'failed' and isinstance(b.exception(bad), ZeroDivisionError)
        assert b.failures() == (bad,) and tuple(b.completed()) == (bad,)
        assert b.cancel_running(bad) is False

    asyncio.run(go())


def test_regression_uninterrupted_runs_are_unchanged():
    from batchlite import Broker

    async def go():
        b = Broker(capacity=3)
        trace = []

        async def step(v):
            trace.append(('body', v, b.current_context()['task_id']))
            await asyncio.sleep(0)
            return v * 2

        b.register('step', step)
        b.set_context(site='local')
        b.add_hook('before', lambda h: trace.append(('before', h.status)))
        b.add_hook('after', lambda h: trace.append(('after', h.status, b.current_context()['site'])))
        a, c = b.enqueue('step', 1), b.enqueue('step', 2)
        assert await b.run_one() is a and a.result() == 2
        assert await b.run_until(c) is c and c.result() == 4
        assert trace == [('before', 'running'), ('body', 1, a.id), ('after', 'succeeded', 'local'),
                         ('before', 'running'), ('body', 2, c.id), ('after', 'succeeded', 'local')]
        assert b.current_context() == {} and b.run_count() == 2
        d = b.enqueue('step', 3)
        assert b.clear() == (d,) and d.status == 'cancelled'
        assert list(await b.drain()) == [] and list(await b.close_and_drain()) == []
        assert b.is_closed() and tuple(b.completed()) == (a, c)

    asyncio.run(go())
