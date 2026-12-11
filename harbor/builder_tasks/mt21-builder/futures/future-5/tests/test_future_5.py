"""Future-5 checks: task-scoped hooks run inside the shared hook pipeline."""

import asyncio

import pytest


def _setup():
    from batchlite import Broker

    b = Broker()
    log = []

    def body(tag):
        def fn(v=None):
            log.append(('body', tag, v))
            return v

        return fn

    b.register('a', body('a'))
    b.register('b', body('b'))
    return b, log


def _hook(b, log, tag, asynchronous=False):
    def sync_hook(h):
        log.append((tag, h.task_name, h.status, b.current_context().get('task_name')))

    async def async_hook(h):
        await asyncio.sleep(0)
        sync_hook(h)

    return async_hook if asynchronous else sync_hook


@pytest.mark.parametrize('runner', ['run_one', 'drain', 'run_until', 'close_and_drain'])
def test_task_hooks_run_after_broker_hooks_in_every_runner(runner):
    async def go():
        b, log = _setup()
        # task hooks registered before and after the broker-wide ones: broker-wide still run first
        b.add_task_hook('a', 'before', _hook(b, log, 'ta-before-1'))
        b.add_task_hook('a', 'after', _hook(b, log, 'ta-after-1', True))
        b.add_hook('before', _hook(b, log, 'g-before-1'))
        b.add_hook('before', _hook(b, log, 'g-before-2', True))
        b.add_hook('after', _hook(b, log, 'g-after-1', True))
        b.add_task_hook('a', 'before', _hook(b, log, 'ta-before-2', True))
        b.add_task_hook('a', 'after', _hook(b, log, 'ta-after-2'))
        b.add_task_hook('b', 'after', _hook(b, log, 'tb-after-1'))
        a1 = b.enqueue('a', 1)
        b1 = b.enqueue('b', 2)
        a2 = b.enqueue('a', 3)
        if runner == 'run_one':
            assert [await b.run_one() for _ in range(3)] == [a1, b1, a2]
        elif runner == 'drain':
            assert list(await b.drain()) == [a1, b1, a2]
        elif runner == 'run_until':
            assert await b.run_until(a2) is a2
        else:
            assert list(await b.close_and_drain()) == [a1, b1, a2]

        def call(name, value):
            before = [('g-before-1', name, 'running', name), ('g-before-2', name, 'running', name)]
            after = [('g-after-1', name, 'succeeded', name)]
            if name == 'a':
                before += [('ta-before-1', name, 'running', name), ('ta-before-2', name, 'running', name)]
                after += [('ta-after-1', name, 'succeeded', name), ('ta-after-2', name, 'succeeded', name)]
            else:
                after += [('tb-after-1', name, 'succeeded', name)]
            return before + [('body', name, value)] + after

        assert log == call('a', 1) + call('b', 2) + call('a', 3)
        assert [h.result() for h in (a1, b1, a2)] == [1, 2, 3]
        assert b.current_context() == {} and b.run_count() == 3

    asyncio.run(go())


def test_task_hook_errors_follow_the_phase_rules():
    async def go():
        b, log = _setup()

        def bad_before(h):
            log.append('bad-before')
            raise ValueError('before refused')

        def bad_after(h):
            log.append('bad-after')
            raise KeyError('after failed')

        b.add_hook('after', _hook(b, log, 'g-after'))
        b.add_task_hook('a', 'before', bad_before)
        b.add_task_hook('a', 'after', _hook(b, log, 'ta-after'))
        failing = b.enqueue('a', 1)
        other = b.enqueue('b', 2)
        assert await b.run_one() is failing
        assert failing.status == 'failed'
        err = b.exception(failing)
        assert isinstance(err, ValueError) and 'before refused' in str(err)
        assert b.failures() == (failing,)
        assert ('g-after', 'a', 'failed', 'a') in log and ('ta-after', 'a', 'failed', 'a') in log
        assert b.current_context() == {}
        assert await b.run_one() is other and other.result() == 2
        assert b.failures() == (failing,)

        b.remove_task_hook('a', 'before', bad_before)
        b.add_task_hook('a', 'after', bad_after)
        h = b.enqueue('a', 3)
        with pytest.raises(KeyError):
            await b.run_one()
        assert h.status == 'succeeded' and h.result() == 3 and 'bad-after' in log
        assert b.current_context() == {} and b.run_count() == 3
        assert b.failures() == (failing,)

    asyncio.run(go())


def test_task_hooks_belong_to_the_exact_name_and_die_with_unregister():
    async def go():
        b, log = _setup()
        b.add_task_hook('a', 'before', _hook(b, log, 'ta'))
        assert b.register_alias('twin', 'a') == 'twin'
        b.add_task_hook('twin', 'after', _hook(b, log, 'twin-after'))
        ha = b.enqueue('a', 1)
        ht = b.enqueue('twin', 2)
        assert list(await b.drain()) == [ha, ht]
        assert log == [('ta', 'a', 'running', 'a'), ('body', 'a', 1),
                       ('body', 'a', 2), ('twin-after', 'twin', 'succeeded', 'twin')]
        del log[:]
        b.enqueue('a', 3)
        with pytest.raises(RuntimeError):
            b.unregister('a')
        await b.drain()
        assert [e[0] for e in log] == ['ta', 'body']
        b.unregister('a')
        b.unregister('twin')
        del log[:]
        b.register('a', lambda v=None: log.append(('fresh', v)) or v)
        b.register('twin', lambda v=None: log.append(('fresh-twin', v)) or v)
        h1, h2 = b.enqueue('a', 4), b.enqueue('twin', 5)
        await b.drain()
        assert log == [('fresh', 4), ('fresh-twin', 5)]
        assert h1.result() == 4 and h2.result() == 5

    asyncio.run(go())


def test_broker_wide_hook_management_never_touches_task_hooks():
    async def go():
        b, log = _setup()
        shared = _hook(b, log, 'shared')
        only_task = _hook(b, log, 'only-task')
        b.add_hook('before', shared)
        b.add_task_hook('a', 'before', shared)
        b.add_task_hook('a', 'before', shared)
        b.add_task_hook('a', 'before', only_task)
        with pytest.raises(ValueError):
            b.remove_hook('before', only_task)
        b.remove_hook('before', shared)
        with pytest.raises(ValueError):
            b.remove_hook('before', shared)
        b.remove_task_hook('a', 'before', shared)
        h = b.enqueue('a', 1)
        await b.run_one()
        assert [e[0] for e in log if e[0] != 'body'] == ['shared', 'only-task']
        del log[:]
        b.clear_hooks('before')
        b.add_hook('after', shared)
        b.clear_hooks('after')
        h2 = b.enqueue('a', 2)
        h3 = b.enqueue('b', 3)
        await b.drain()
        assert [e[0] for e in log if e[0] != 'body'] == ['shared', 'only-task']
        assert h.result() == 1 and h2.result() == 2 and h3.result() == 3
        b.remove_task_hook('a', 'before', shared)
        b.remove_task_hook('a', 'before', only_task)
        del log[:]
        b.enqueue('a', 4)
        await b.run_one()
        assert log == [('body', 'a', 4)]

    asyncio.run(go())


def test_validation_errors_change_nothing():
    async def go():
        b, log = _setup()
        hook = _hook(b, log, 'hook')
        b.add_task_hook('a', 'before', hook)
        with pytest.raises(KeyError):
            b.add_task_hook('ghost', 'before', hook)
        with pytest.raises(KeyError):
            b.remove_task_hook('ghost', 'before', hook)
        with pytest.raises(ValueError):
            b.add_task_hook('a', 'during', hook)
        with pytest.raises(TypeError):
            b.add_task_hook('a', 'after', 42)
        with pytest.raises(KeyError):
            b.remove_task_hook('a', 'during', hook)
        for name, phase, cb in (('a', 'after', hook), ('b', 'before', hook), ('a', 'before', lambda h: None)):
            with pytest.raises(ValueError):
                b.remove_task_hook(name, phase, cb)
        global_after = _hook(b, log, 'global-after')
        b.add_hook('after', global_after)
        with pytest.raises(ValueError):
            b.remove_task_hook('a', 'after', global_after)
        h = b.enqueue('a', 1)
        await b.run_one()
        assert [e[0] for e in log if e[0] != 'body'] == ['hook', 'global-after']
        assert h.result() == 1

    asyncio.run(go())


def test_regression_broker_wide_hooks_unchanged():
    async def go():
        b, log = _setup()
        first, second = _hook(b, log, 'first'), _hook(b, log, 'second', True)
        b.add_hook('before', first)
        b.add_hook('before', second)
        b.add_hook('after', _hook(b, log, 'after'))
        with pytest.raises(ValueError):
            b.add_hook('sideways', first)
        with pytest.raises(TypeError):
            b.add_hook('before', None)
        h = b.enqueue('b', 7)
        assert await b.run_one() is h
        assert [e[0] for e in log] == ['first', 'second', 'body', 'after']
        del log[:]
        b.remove_hook('before', first)
        with pytest.raises(KeyError):
            b.remove_hook('sideways', first)
        with pytest.raises(ValueError):
            b.remove_hook('before', first)
        b.enqueue('a', 8)
        await b.run_one()
        assert [e[0] for e in log] == ['second', 'body', 'after']
        b.clear_hooks('after')
        del log[:]
        b.enqueue('b', 9)
        await b.run_one()
        assert [e[0] for e in log] == ['second', 'body']
        assert b.current_context() == {}

    asyncio.run(go())
