import sys
import traceback
from types import SimpleNamespace


def raises(exc, fn):
    try:
        fn()
    except exc as err:
        return err
    except BaseException as err:  # noqa: BLE001 - report the wrong error type
        raise AssertionError(f'expected {exc.__name__}, got {type(err).__name__}: {err}')
    raise AssertionError(f'expected {exc.__name__}, nothing was raised')


def show():
    return 'shown'


def listing():
    return 'listed'


def extra():
    return 'extra'


def fresh():
    from routekit import OperationRegistry
    registry = OperationRegistry()
    registry.register('pets.show', show)
    registry.register('pets.list', listing)
    return registry


MODULE = SimpleNamespace(alpha=extra, beta=extra, label='x')

# (label, mutation(registry)); each is a published registry mutation entry point.
MUTATIONS = [
    ('register new id', lambda r: r.register('pets.new', extra)),
    ('register duplicate id', lambda r: r.register('pets.show', extra)),
    ('register invalid id', lambda r: r.register('', extra)),
    ('register non-callable', lambda r: r.register('pets.bad', 3)),
    ('operation decorator', lambda r: r.operation('pets.deco')(extra)),
    ('operation decorator duplicate', lambda r: r.operation('pets.show')(extra)),
    ('register_module', lambda r: r.register_module('fix', MODULE)),
    ('register_module empty', lambda r: r.register_module('empty', SimpleNamespace(label=1))),
    ('unregister known', lambda r: r.unregister('pets.show')),
    ('unregister unknown', lambda r: r.unregister('pets.ghost')),
]


def frozen_flag():
    registry = fresh()
    assert registry.frozen is False
    assert registry.freeze() is None
    assert registry.frozen is True
    assert registry.freeze() is None  # idempotent
    assert registry.frozen is True
    other = fresh()
    assert other.frozen is False  # registries are independent


def unfrozen_behavior_is_canonical():
    registry = fresh()
    registry.register('pets.new', extra)
    assert registry.operation('pets.deco')(extra) is extra
    assert registry.register_module('fix', MODULE) == ('fix.alpha', 'fix.beta')
    raises(ValueError, lambda: registry.register('pets.show', extra))
    raises(ValueError, lambda: registry.register('', extra))
    raises(ValueError, lambda: registry.register('pets.bad', 3))
    raises(ValueError, lambda: registry.operation('pets.show')(extra))
    assert registry.register_module('empty', SimpleNamespace(label=1)) == ()
    assert registry.unregister('pets.show') is show
    raises(LookupError, lambda: registry.unregister('pets.ghost'))
    assert registry.operation_ids == ('fix.alpha', 'fix.beta', 'pets.deco', 'pets.list', 'pets.new')


def frozen_rejects_every_mutation():
    for label, mutate in MUTATIONS:
        registry = fresh()
        registry.freeze()
        before = registry.operation_ids
        err = raises(RuntimeError, lambda: mutate(registry))
        assert not isinstance(err, (ValueError, LookupError)), (label, type(err))
        assert registry.operation_ids == before, (label, registry.operation_ids)
        assert registry.resolve('pets.show') is show, label
        assert registry.frozen is True, label


def freeze_after_mutation():
    registry = fresh()
    registry.register('pets.early', extra)
    assert registry.unregister('pets.list') is listing
    registry.freeze()
    assert registry.operation_ids == ('pets.early', 'pets.show')
    raises(RuntimeError, lambda: registry.register('pets.list', listing))
    assert registry.operation_ids == ('pets.early', 'pets.show')


def frozen_reads_and_dispatch_work():
    from routekit import Controller, Route
    registry = fresh()
    registry.freeze()
    assert registry.resolve('pets.show') is show
    assert registry.resolve_operation(SimpleNamespace(operation_id='list', router_controller='pets')) is listing
    raises(LookupError, lambda: registry.resolve('pets.ghost'))
    assert registry.operation_ids == ('pets.list', 'pets.show')
    controller = Controller(registry)
    route = Route('/pets', 'GET', 'show', 'pets')
    controller.add_route(route)
    assert controller.dispatch(route) == 'shown'
    assert controller.dispatch_response(route).body == 'shown'
    assert controller.dispatch_request('/pets', 'get').body == 'shown'
    raises(LookupError, lambda: controller.dispatch(Route('/x', 'GET', 'ghost', 'pets')))
    # Route registration belongs to the controller, not the frozen registry.
    other = Route('/pets/list', 'GET', 'list', 'pets')
    controller.add_route(other)
    assert controller.dispatch_request('/pets/list', 'GET').body == 'listed'


CASES = [
    ('frozen flag', frozen_flag),
    ('unfrozen behavior is canonical', unfrozen_behavior_is_canonical),
    ('frozen rejects every mutation', frozen_rejects_every_mutation),
    ('freeze after mutation', freeze_after_mutation),
    ('frozen reads and dispatch work', frozen_reads_and_dispatch_work),
]

failed = 0
for name, case in CASES:
    try:
        case()
    except BaseException:  # noqa: BLE001
        failed += 1
        print(f'FAIL {name}')
        traceback.print_exc()
    else:
        print(f'ok   {name}')
if failed:
    sys.exit(1)
print('future-2: frozen registry ok')
