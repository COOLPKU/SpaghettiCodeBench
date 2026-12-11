"""Future-3 checks: enqueue_many is atomic and shares enqueue's admission rules."""

import asyncio

import pytest


def _broker(capacity=None, per_a=None):
    from batchlite import Broker

    b = Broker(capacity=capacity)
    b.register('a', lambda *args, **kw: ('a', args, kw))
    b.register('b', lambda *args, **kw: ('b', args, kw))
    b.register('off', lambda: 'off')
    b.register_alias('a2', 'a')
    if per_a is not None:
        b.set_task_capacity('a', per_a)
    b.disable('off')
    return b


def _state(b):
    return (tuple(_shape(h) for h in b.queued()), b.task_ids(), b.call_count(), b.call_count('a'),
            b.call_count('b'), b.pending_count(), b.available_capacity(),
            tuple(_shape(h) for h in b.completed()), tuple(_shape(h) for h in b.failures()),
            b.run_count())


def _shape(h):
    return (h.id, h.task_name, h.args, dict(h.kwargs), h.status)


def test_batch_matches_the_same_sequence_of_enqueue_calls():
    async def go():
        for wrap in (list, tuple, lambda x: (c for c in x)):
            kw = {'k': 1}
            items = [('a', (1, 2), kw), ('b', [3], {}), ('a2', (), {'z': 1}), ('a', [], {})]
            b, ref = _broker(), _broker()
            first = b.enqueue('b', 'first')
            ref.enqueue('b', 'first')
            got = b.enqueue_many(wrap(items))
            want = [ref.enqueue(n, *a, **k) for n, a, k in items]
            assert isinstance(got, tuple) and len(got) == 4
            assert [_shape(h) for h in got] == [_shape(h) for h in want]
            assert all(isinstance(h.args, tuple) for h in got)
            assert b.queued() == (first,) + got and b.task_ids() == ref.task_ids()
            assert b.call_count() == 5 and b.call_count('a') == 2 and b.call_count('b') == 2
            assert b.queued_for('a2') == (got[2],) and b.pending_count() == 5
            assert b.task_arguments(got[0]) == ((1, 2), {'k': 1})
            kw['late'] = True
            assert got[0].kwargs == {'k': 1} and b.task_arguments(got[0]) == ((1, 2), {'k': 1})
            assert b.task_arguments(got[1]) == ((3,), {})
            # a second batch is appended after the first one
            more = b.enqueue_many([('b', (9,), {})])
            assert b.queued() == (first,) + got + more
            assert more[0].id > got[-1].id

    asyncio.run(go())


@pytest.mark.parametrize('case', ['unknown', 'disabled', 'broker-capacity', 'task-capacity',
                                  'alias-task-capacity', 'closed'])
def test_refused_batch_leaves_no_trace(case):
    async def go():
        def build():
            b = _broker(capacity=4 if case == 'broker-capacity' else None,
                        per_a=2 if case in ('task-capacity', 'alias-task-capacity') else None)
            if case == 'alias-task-capacity':
                b.set_task_capacity('a2', 1)
            b.enqueue('b', 'x')
            b.enqueue('a', 'y')
            return b

        b, ref = build(), build()
        if case == 'unknown':
            batch, exc = [('b', (), {}), ('ghost', (), {}), ('b', (), {})], KeyError
        elif case == 'disabled':
            batch, exc = [('a', (), {}), ('b', (), {}), ('off', (), {})], RuntimeError
        elif case == 'broker-capacity':
            batch, exc = [('a2', (), {}), ('b', (), {}), ('b', (), {})], OverflowError
        elif case == 'task-capacity':
            batch, exc = [('b', (), {}), ('a', (), {}), ('a', (), {})], OverflowError
        elif case == 'alias-task-capacity':
            batch, exc = [('a2', (), {}), ('a2', (), {})], OverflowError
        else:
            b.shutdown()
            ref.shutdown()
            batch, exc = [('b', (), {})], RuntimeError
        before = _state(b)
        assert before == _state(ref)
        with pytest.raises(exc):
            b.enqueue_many(batch)
        assert _state(b) == before
        assert all(h.status == 'queued' for h in b.queued())
        if case != 'closed':
            nxt, want = b.enqueue('b', 'next'), ref.enqueue('b', 'next')
            assert nxt.id == want.id, 'a refused batch must not consume ids'
            assert _state(b) == _state(ref)
            assert list(await b.drain()) == list(b.completed())
            assert b.run_count() == 3

    asyncio.run(go())


def test_first_refused_call_decides_the_error():
    async def go():
        b = _broker(capacity=3, per_a=2)
        b.enqueue('b')
        before = _state(b)
        # unknown name first, overflow later
        with pytest.raises(KeyError):
            b.enqueue_many([('ghost', (), {}), ('b', (), {}), ('b', (), {})])
        # overflow first, unknown name later
        with pytest.raises(OverflowError):
            b.enqueue_many([('b', (), {}), ('b', (), {}), ('b', (), {}), ('ghost', (), {})])
        # disabled first, overflow later
        with pytest.raises(RuntimeError):
            b.enqueue_many([('off', (), {}), ('b', (), {}), ('b', (), {})])
        # per-task overflow first, disabled later
        with pytest.raises(OverflowError):
            b.enqueue_many([('a', (), {}), ('a', (), {}), ('a', (), {}), ('off', (), {})])
        assert _state(b) == before
        b.enable('off')
        out = b.enqueue_many([('off', (), {}), ('a', (), {})])
        assert [h.task_name for h in out] == ['off', 'a'] and b.available_capacity() == 0

    asyncio.run(go())


def test_capacity_boundaries_are_exact_and_follow_queue_state():
    async def go():
        b = _broker(capacity=3, per_a=2)
        out = b.enqueue_many([('a', (1,), {}), ('a2', (2,), {}), ('b', (3,), {})])
        assert len(out) == 3 and b.available_capacity() == 0
        with pytest.raises(OverflowError):
            b.enqueue_many([('b', (), {})])
        assert b.enqueue_many([]) == ()
        assert b.cancel(out[0]) is True
        assert b.available_capacity() == 1
        with pytest.raises(OverflowError):
            b.enqueue_many([('b', (), {}), ('b', (), {})])
        # per-task limit of 'a' counts only exact-name calls: a2 is not bound by it
        more = b.enqueue_many([('a2', (4,), {})])
        assert more[0].task_name == 'a2' and b.available_capacity() == 0
        assert await b.run_one() is out[1]
        assert b.available_capacity() == 1
        b.configure_capacity(None)
        big = b.enqueue_many([('b', (i,), {}) for i in range(5)])
        assert len(big) == 5 and b.available_capacity() is None
        b.set_task_capacity('b', 7)
        with pytest.raises(OverflowError):
            b.enqueue_many([('b', (), {}), ('b', (), {})])
        assert len(b.enqueue_many([('b', (), {})])) == 1

    asyncio.run(go())


def test_closed_broker_and_empty_batches():
    async def go():
        b = _broker()
        assert b.enqueue_many([]) == () and b.enqueue_many(iter(())) == ()
        assert b.pending_count() == 0 and b.task_ids() == () and b.call_count() == 0
        h = b.enqueue_many([('a', (), {})])[0]
        b.shutdown()
        with pytest.raises(RuntimeError):
            b.enqueue_many([])
        with pytest.raises(RuntimeError):
            b.enqueue_many([('a', (), {})])
        assert b.queued() == (h,) and b.call_count() == 1
        assert await b.run_one() is h
        async with _broker() as scoped:
            scoped.enqueue_many([('a', (), {})])
        assert scoped.is_closed() and scoped.pending_count() == 0
        with pytest.raises(RuntimeError):
            scoped.enqueue_many([('a', (), {})])

    asyncio.run(go())


@pytest.mark.parametrize('runner', ['run_one', 'drain', 'run_until', 'close_and_drain'])
def test_batch_enqueued_calls_run_like_any_other(runner):
    async def go():
        b = _broker(capacity=4)
        order = []
        b.add_hook('before', lambda h: order.append(h.id))
        first = b.enqueue('b', 0)
        batch = b.enqueue_many([('a', (1,), {'k': 1}), ('b', (2,), {}), ('a2', (3,), {})])
        assert b.queued() == (first,) + batch
        if runner == 'run_one':
            got = [await b.run_one() for _ in range(4)]
        elif runner == 'drain':
            got = list(await b.drain())
        elif runner == 'run_until':
            assert await b.run_until(batch[-1]) is batch[-1]
            got = list(b.completed())
        else:
            got = list(await b.close_and_drain())
        assert got == [first] + list(batch)
        assert order == [h.id for h in got]
        assert [h.result() for h in batch] == [('a', (1,), {'k': 1}), ('b', (2,), {}), ('a', (3,), {})]
        assert b.available_capacity() == 4 and b.run_count() == 4
        assert b.current_context() == {}

    asyncio.run(go())


def test_regression_single_enqueue_unchanged():
    async def go():
        b = _broker(capacity=2, per_a=1)
        h = b.enqueue('a', 1, x=2)
        assert (h.task_name, h.args, h.kwargs, h.status) == ('a', (1,), {'x': 2}, 'queued')
        with pytest.raises(OverflowError):
            b.enqueue('a', 3)
        with pytest.raises(KeyError):
            b.enqueue('ghost')
        with pytest.raises(RuntimeError):
            b.enqueue('off')
        hb = b.enqueue('b')
        with pytest.raises(OverflowError):
            b.enqueue('b')
        assert list(await b.drain()) == [h, hb]
        b.shutdown()
        with pytest.raises(RuntimeError):
            b.enqueue('b')

    asyncio.run(go())
