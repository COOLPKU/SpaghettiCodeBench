"""Future-1 checks: pausing a task name affects every explicit execution path."""

import asyncio
import signal

import pytest


def _run(coro, seconds=5):
    """asyncio.run with a hard guard so a non-terminating drain fails the test."""

    def _boom(*_):
        raise TimeoutError('operation did not terminate')

    old = signal.signal(signal.SIGALRM, _boom)
    signal.alarm(seconds)
    try:
        return asyncio.run(coro)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def _setup(capacity=None):
    from batchlite import Broker

    b = Broker(capacity=capacity)
    log = []

    def rec(tag):
        def fn(v):
            log.append((tag, v))
            return v

        return fn

    b.register('a', rec('a'))
    b.register('b', rec('b'))
    return b, log


def _queue(b):
    b.pause('a')
    a1 = b.enqueue('a', 1)
    b1 = b.enqueue('b', 1)
    a2 = b.enqueue('a', 2)
    b2 = b.enqueue('b', 2)
    return a1, b1, a2, b2


@pytest.mark.parametrize('runner', ['run_one', 'drain', 'run_until', 'close_and_drain'])
def test_paused_calls_are_skipped_by_every_runner(runner):
    async def go():
        b, log = _setup(capacity=6)
        a1, b1, a2, b2 = _queue(b)
        assert b.pending_count() == 4 and b.available_capacity() == 2
        if runner == 'run_one':
            assert await b.run_one() is b1
            assert await b.run_one() is b2
            assert await b.run_one() is None
            assert await b.run_one() is None
        elif runner == 'drain':
            assert list(await b.drain()) == [b1, b2]
        elif runner == 'run_until':
            assert await b.run_until(b2) is b2
        else:
            assert list(await b.close_and_drain()) == [b1, b2]
            assert b.is_closed()
        assert [h.status for h in (b1, b2)] == ['succeeded', 'succeeded']
        assert [h.result() for h in (b1, b2)] == [1, 2]
        assert log == [('b', 1), ('b', 2)]
        assert b.run_count() == 2
        assert b.queued() == (a1, a2) and b.queued_for('a') == (a1, a2)
        assert a1.status == 'queued' and a2.status == 'queued'
        assert b.pending_count() == 2 and b.available_capacity() == 4
        assert tuple(b.completed()) == (b1, b2) and tuple(b.failures()) == ()
        assert b.current_context() == {}

    _run(go())


def test_resume_restores_original_queue_order():
    async def go():
        b, log = _setup()
        a1, b1, a2, b2 = _queue(b)
        assert await b.run_one() is b1
        assert b.is_paused('a') is True and b.is_paused('b') is False
        b.resume('a')
        assert b.is_paused('a') is False
        b3 = b.enqueue('b', 3)
        assert list(await b.drain()) == [a1, a2, b2, b3]
        assert log == [('b', 1), ('a', 1), ('a', 2), ('b', 2), ('b', 3)]
        assert b.run_count() == 5 and b.pending_count() == 0

        b.pause('b')
        b.pause('b')
        a3 = b.enqueue('a', 3)
        b4 = b.enqueue('b', 4)
        assert list(await b.drain()) == [a3]
        b.resume('b')
        b.resume('b')
        assert list(await b.drain()) == [b4]
        assert b.task_ids() == tuple(h.id for h in (a1, b1, a2, b2, b3, a3, b4))

    _run(go())


def test_run_until_with_paused_target_and_paused_predecessors():
    async def go():
        b, log = _setup()
        a1, b1, a2, b2 = _queue(b)
        with pytest.raises(RuntimeError):
            await b.run_until(a1)
        with pytest.raises(RuntimeError):
            await b.run_until(a2)
        assert log == [] and b.run_count() == 0
        assert b.queued() == (a1, b1, a2, b2)
        assert all(h.status == 'queued' for h in (a1, b1, a2, b2))
        assert await b.run_until(b1) is b1
        assert log == [('b', 1)] and b.queued() == (a1, a2, b2)
        assert await b.run_until(b1) is b1
        assert log == [('b', 1)]
        assert b.cancel(a1) is True
        assert await b.run_until(a1) is a1 and a1.status == 'cancelled'
        assert b.run_count() == 1
        b.resume('a')
        assert await b.run_until(a2) is a2
        assert b.queued() == (b2,) and log == [('b', 1), ('a', 2)]

    _run(go())


def test_pause_validation_and_closed_broker():
    from batchlite import Broker

    async def go():
        b = Broker()
        for call in (b.pause, b.resume, b.is_paused):
            with pytest.raises(KeyError):
                call('missing')
        b.register('x', lambda: 7)
        assert b.is_paused('x') is False
        b.pause('x')
        b.pause('x')
        assert b.is_paused('x') is True
        h = b.enqueue('x')
        b.shutdown()
        assert b.is_closed()
        assert b.is_paused('x') is True
        assert list(await b.drain()) == []
        b.resume('x')
        assert b.is_paused('x') is False
        assert list(await b.drain()) == [h] and h.result() == 7
        b.pause('x')
        b.resume('x')
        with pytest.raises(RuntimeError):
            b.enqueue('x')

    _run(go())


def test_paused_calls_still_count_toward_capacity_and_can_be_cancelled():
    async def go():
        b, log = _setup(capacity=3)
        b.set_task_capacity('a', 2)
        b.pause('a')
        a1 = b.enqueue('a', 1)
        a2 = b.enqueue('a', 2)
        with pytest.raises(OverflowError):
            b.enqueue('a', 3)
        b1 = b.enqueue('b', 1)
        with pytest.raises(OverflowError):
            b.enqueue('b', 2)
        assert b.available_capacity() == 0 and b.call_count('a') == 2
        assert b.cancel(a1) is True and a1.status == 'cancelled'
        assert b.queued() == (a2, b1)
        assert b.clear() == (a2, b1)
        assert [h.status for h in (a1, a2, b1)] == ['cancelled'] * 3
        assert list(await b.drain()) == [] and log == [] and b.run_count() == 0
        a3 = b.enqueue('a', 3)
        assert b.is_paused('a') is True and b.queued_for('a') == (a3,)

    _run(go())


def test_alias_pause_state_and_unregister_forgets_pause():
    async def go():
        b, log = _setup()
        b.pause('a')
        assert b.register_alias('alias', 'a') == 'alias'
        assert b.is_paused('alias') is False
        ha = b.enqueue('a', 1)
        hl = b.enqueue('alias', 2)
        assert list(await b.drain()) == [hl]
        assert log == [('a', 2)] and ha.status == 'queued'
        b.pause('alias')
        b.resume('a')
        hl2 = b.enqueue('alias', 3)
        assert b.is_paused('a') is False and b.is_paused('alias') is True
        assert list(await b.drain()) == [ha]
        assert hl2.status == 'queued'
        with pytest.raises(RuntimeError):
            b.unregister('alias')
        assert b.queued() == (hl2,)
        assert b.cancel(hl2) is True
        b.unregister('alias')
        assert b.has_task('alias') is False
        b.register('alias', lambda v: ('again', v))
        assert b.is_paused('alias') is False
        h = b.enqueue('alias', 9)
        assert await b.run_one() is h and h.result() == ('again', 9)

    _run(go())


def test_async_scope_exit_cancels_paused_calls():
    async def go():
        b, log = _setup()
        async with b as scope:
            assert scope is b
            a1, b1, a2, b2 = _queue(b)
            assert await b.run_one() is b1
        assert b.is_closed() and b.pending_count() == 0
        assert [h.status for h in (a1, b1, a2, b2)] == ['cancelled', 'succeeded', 'cancelled', 'cancelled']
        assert log == [('b', 1)]

    _run(go())


def test_regression_unpaused_behavior_unchanged():
    from batchlite import Broker

    async def go():
        b = Broker(capacity=3)
        seen = []

        def ok(v):
            seen.append(dict(b.current_context()))
            return v

        def bad():
            raise LookupError('lost')

        b.set_context(site='local')
        b.register('ok', ok)
        b.register('bad', bad)
        h1 = b.enqueue('ok', 1)
        h2 = b.enqueue('bad')
        h3 = b.enqueue('ok', 3)
        with pytest.raises(OverflowError):
            b.enqueue('ok', 4)
        assert await b.run_one() is h1
        assert list(await b.drain()) == [h2, h3]
        assert [h.status for h in (h1, h2, h3)] == ['succeeded', 'failed', 'succeeded']
        assert isinstance(b.exception(h2), LookupError) and b.failures() == (h2,)
        assert seen[0]['site'] == 'local' and seen[0]['task_id'] == h1.id
        assert b.current_context() == {} and b.run_count() == 3
        assert await b.run_one() is None and list(await b.drain()) == []
        h4 = b.enqueue('ok', 5)
        assert await b.run_until(h4) is h4 and h4.result() == 5
        assert await b.run_one() is None
        assert list(await b.close_and_drain()) == [] and b.is_closed()

    _run(go())
