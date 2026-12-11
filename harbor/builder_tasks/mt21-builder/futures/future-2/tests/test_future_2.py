"""Future-2 checks: per-task failure counting and the failure limit."""

import asyncio

import pytest


def _setup(source, capacity=None):
    """Broker with 'flaky' (fails by `source`), 'good' and a bystander 'other'."""
    from batchlite import Broker

    b = Broker(capacity=capacity)

    def good(v=None):
        return v

    def flaky_body(v=None):
        raise ValueError('flaky %s' % (v,))

    async def flaky_async(v=None):
        await asyncio.sleep(0)
        raise ValueError('flaky %s' % (v,))

    if source == 'body':
        b.register('flaky', flaky_body)
    elif source == 'async-body':
        b.register('flaky', flaky_async)
    else:
        b.register('flaky', good)

        def hook(h):
            if h.task_name == 'flaky':
                raise ValueError('hook refuses')

        b.add_hook('before', hook)
    b.register('good', good)
    b.register('other', flaky_body)
    return b


def _snapshot(b):
    return (b.queued(), b.task_ids(), b.call_count(), b.pending_count(), b.run_count())


@pytest.mark.parametrize('source', ['body', 'async-body', 'before-hook'])
@pytest.mark.parametrize('runner', ['run_one', 'drain', 'run_until', 'close_and_drain'])
def test_failures_trip_the_limit_in_every_runner(source, runner):
    async def go():
        b = _setup(source)
        assert b.failure_count('flaky') == 0
        b.set_failure_limit('flaky', 2)
        f1, f2, f3 = (b.enqueue('flaky', i) for i in (1, 2, 3))
        g = b.enqueue('good', 'g')
        if runner == 'run_one':
            assert await b.run_one() is f1
            assert b.failure_count('flaky') == 1
            b.enqueue('flaky', 'still allowed at count 1')
            assert await b.run_one() is f2
            extra = 1
        elif runner == 'drain':
            assert list(await b.drain())[:2] == [f1, f2]
            extra = 0
        elif runner == 'run_until':
            assert await b.run_until(f2) is f2
            extra = 0
        else:
            assert list(await b.close_and_drain())[:2] == [f1, f2]
            extra = 0
        assert f1.status == f2.status == 'failed'
        assert isinstance(b.exception(f1), ValueError)
        if runner in ('drain', 'close_and_drain'):
            # the already queued third call ran as well and was counted
            assert f3.status == 'failed' and g.status == 'succeeded'
            assert b.failure_count('flaky') == 3
        else:
            assert b.failure_count('flaky') == 2
            assert f3.status == 'queued'
        if runner != 'close_and_drain':
            before = _snapshot(b)
            with pytest.raises(RuntimeError):
                b.enqueue('flaky', 'refused')
            assert _snapshot(b) == before
            assert b.enqueue('good', 1).task_name == 'good'
            assert b.enqueue('other').task_name == 'other'
            # queued calls of the limited name still run
            if runner != 'drain':
                assert f3 in b.queued()
            await b.drain()
            assert f3.status == 'failed' and b.failure_count('flaky') == 3 + extra
        assert b.failure_count('good') == 0

    asyncio.run(go())


def test_set_limit_reset_and_removal_change_enqueue_acceptance():
    async def go():
        b = _setup('body')
        for i in range(3):
            b.enqueue('flaky', i)
        await b.drain()
        assert b.failure_count('flaky') == 3
        b.enqueue('flaky', 'no limit yet')
        b.set_failure_limit('flaky', 3)
        with pytest.raises(RuntimeError):
            b.enqueue('flaky', 'at limit')
        b.set_failure_limit('flaky', 4)
        h = b.enqueue('flaky', 'raised limit')
        assert h.status == 'queued'
        b.set_failure_limit('flaky', 1)
        with pytest.raises(RuntimeError):
            b.enqueue('flaky', 'lowered below count')
        b.set_failure_limit('flaky', None)
        assert b.enqueue('flaky', 'limit removed').status == 'queued'
        b.set_failure_limit('flaky', 3)
        with pytest.raises(RuntimeError):
            b.enqueue('flaky', 'again')
        assert b.reset_failures('flaky') == 3
        assert b.failure_count('flaky') == 0
        assert b.enqueue('flaky', 'after reset').status == 'queued'
        assert b.reset_failures('good') == 0
        assert b.reset_failures('flaky') == 0
        await b.drain()
        assert b.failure_count('flaky') == 4
        with pytest.raises(RuntimeError):
            b.enqueue('flaky', 'tripped again')
        assert b.failure_count('other') == 0

    asyncio.run(go())


def test_only_failed_calls_are_counted():
    from batchlite import Broker

    async def go():
        b = Broker()
        b.register('flaky', lambda: 1 / 0)
        b.register('good', lambda: 'ok')
        order = []
        b.add_hook('after', lambda h: order.append((h.task_name, h.status)))
        ok = b.enqueue('good')
        c1 = b.enqueue('flaky')
        c2 = b.enqueue('flaky')
        assert b.cancel(c1) is True
        assert await b.run_one() is ok
        assert await b.run_one() is c2
        assert order == [('good', 'succeeded'), ('flaky', 'failed')]
        assert b.failure_count('flaky') == 1 and b.failure_count('good') == 0
        c3 = b.enqueue('flaky')
        assert b.clear() == (c3,)
        assert b.failure_count('flaky') == 1
        async with b:
            c4 = b.enqueue('flaky')
        assert c4.status == 'cancelled' and b.failure_count('flaky') == 1
        assert b.failures() == (c2,)

    asyncio.run(go())


def test_failure_is_counted_even_when_an_after_hook_raises():
    from batchlite import Broker

    async def go():
        b = Broker()
        b.register('flaky', lambda: 1 / 0)

        def boom(h):
            raise KeyError('after hook')

        b.add_hook('after', boom)
        b.set_failure_limit('flaky', 1)
        h = b.enqueue('flaky')
        with pytest.raises(KeyError):
            await b.run_one()
        assert h.status == 'failed' and isinstance(b.exception(h), ZeroDivisionError)
        assert b.failure_count('flaky') == 1
        assert b.current_context() == {}
        with pytest.raises(RuntimeError):
            b.enqueue('flaky')

    asyncio.run(go())


def test_aliases_are_counted_separately_and_unregister_forgets():
    async def go():
        b = _setup('body')
        assert b.register_alias('twin', 'flaky') == 'twin'
        b.set_failure_limit('flaky', 1)
        assert b.failure_count('twin') == 0
        b.enqueue('twin', 1)
        await b.drain()
        assert b.failure_count('twin') == 1 and b.failure_count('flaky') == 0
        assert b.enqueue('twin', 2).status == 'queued'
        b.set_failure_limit('twin', 2)
        await b.drain()
        assert b.failure_count('twin') == 2
        with pytest.raises(RuntimeError):
            b.enqueue('twin', 3)
        h = b.enqueue('flaky', 4)
        await b.run_one()
        assert h.status == 'failed' and b.failure_count('flaky') == 1
        with pytest.raises(RuntimeError):
            b.enqueue('flaky', 5)
        assert b.reset_failures('twin') == 2
        assert b.failure_count('flaky') == 1
        b.enqueue('twin', 6)
        with pytest.raises(RuntimeError):
            b.unregister('twin')
        await b.drain()
        b.unregister('twin')
        with pytest.raises(KeyError):
            b.failure_count('twin')
        b.register('twin', lambda v=None: v)
        assert b.failure_count('twin') == 0
        assert b.enqueue('twin', 7).status == 'queued'

    asyncio.run(go())


def test_validation_errors_leave_state_untouched():
    async def go():
        b = _setup('body')
        for call, args in ((b.set_failure_limit, ('nope', 1)),
                           (b.failure_count, ('nope',)),
                           (b.reset_failures, ('nope',))):
            with pytest.raises(KeyError):
                call(*args)
        b.set_failure_limit('flaky', 2)
        for bad in (0, -1, True, False, 1.5, '2', [1]):
            with pytest.raises(ValueError):
                b.set_failure_limit('flaky', bad)
        b.enqueue('flaky', 1)
        b.enqueue('flaky', 2)
        await b.drain()
        assert b.failure_count('flaky') == 2
        with pytest.raises(RuntimeError):
            b.enqueue('flaky', 3)
        assert b.call_count('flaky') == 2
        b.disable('good')
        with pytest.raises(RuntimeError):
            b.enqueue('good')
        b.enable('good')
        capped = _setup('body', capacity=1)
        capped.enqueue('good')
        with pytest.raises(OverflowError):
            capped.enqueue('good')
        capped.shutdown()
        with pytest.raises(RuntimeError):
            capped.enqueue('good')

    asyncio.run(go())


def test_regression_without_limits_nothing_is_refused():
    async def go():
        b = _setup('body')
        hs = [b.enqueue('flaky', i) for i in range(5)] + [b.enqueue('good', 'x')]
        out = list(await b.drain())
        assert out == hs
        assert b.failures() == tuple(hs[:5])
        assert [h.status for h in hs] == ['failed'] * 5 + ['succeeded']
        assert b.failure_count('flaky') == 5
        assert b.enqueue('flaky', 'unlimited').status == 'queued'
        assert b.run_count() == 6 and b.current_context() == {}

    asyncio.run(go())
