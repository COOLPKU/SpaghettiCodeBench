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


def record(operation_id, controller=None):
    return SimpleNamespace(operation_id=operation_id, router_controller=controller)


def expect_failure(label, exc, expected_id, fn):
    err = raises(exc, fn)
    assert isinstance(getattr(err, 'operation_id', None), str), (label, 'operation_id missing', type(err).__name__)
    assert err.operation_id == expected_id, (label, err.operation_id, expected_id)


def handler():
    return 'ok'


def fixtures():
    return {'pets': SimpleNamespace(show=handler, not_callable=3),
            'api.pets': SimpleNamespace(show=handler, not_callable=None)}


def registry_cases():
    from routekit import OperationRegistry
    registry = OperationRegistry()
    registry.register('pets.show', handler)
    before = registry.operation_ids
    cases = [
        ('registry.resolve unknown', LookupError, 'pets.nope', lambda: registry.resolve('pets.nope')),
        ('registry.resolve bare id', LookupError, 'nope', lambda: registry.resolve('nope')),
        ('registry.unregister unknown', LookupError, 'pets.gone', lambda: registry.unregister('pets.gone')),
        ('registry.resolve_operation qualified', LookupError, 'pets.nope',
         lambda: registry.resolve_operation(record('nope', 'pets'))),
        ('registry.resolve_operation dotted', LookupError, 'api.nope',
         lambda: registry.resolve_operation(record('api.nope', 'ignored'))),
    ]
    for label, exc, expected, fn in cases:
        expect_failure(label, exc, expected, fn)
    assert registry.operation_ids == before
    assert registry.resolve('pets.show') is handler
    assert registry.resolve_operation(record('show', 'pets')) is handler
    assert registry.unregister('pets.show') is handler


def fixture_cases():
    from routekit import (resolve_callable, resolve_from_fixtures, resolve_many,
                          resolve_operation, resolve_relative)
    mods = fixtures()
    snapshot = dict(mods)
    cases = [
        ('from_fixtures attribute', LookupError, 'pets.nope', lambda: resolve_from_fixtures(record('nope', 'pets'), mods)),
        ('from_fixtures module', ModuleNotFoundError, 'ghost.f', lambda: resolve_from_fixtures(record('ghost.f'), mods)),
        ('from_fixtures qualified module', ModuleNotFoundError, 'ghost.f',
         lambda: resolve_from_fixtures(record('f', 'ghost'), mods)),
        ('callable attribute', LookupError, 'pets.nope', lambda: resolve_callable(record('pets.nope'), mods)),
        ('callable module', ModuleNotFoundError, 'ghost.f', lambda: resolve_callable(record('ghost.f'), mods)),
        ('callable not callable', TypeError, 'pets.not_callable', lambda: resolve_callable(record('pets.not_callable'), mods)),
        ('callable qualified not callable', TypeError, 'pets.not_callable',
         lambda: resolve_callable(record('not_callable', 'pets'), mods)),
        ('many first failure', LookupError, 'pets.nope',
         lambda: resolve_many([record('pets.show'), record('pets.nope'), record('ghost.f')], mods)),
        ('many module failure', ModuleNotFoundError, 'ghost.f',
         lambda: resolve_many(iter([record('pets.show'), record('ghost.f')]), mods)),
        ('many not callable', TypeError, 'pets.not_callable',
         lambda: resolve_many([record('pets.not_callable')], mods)),
        ('operation stdlib attribute', LookupError, 'math.nope', lambda: resolve_operation(record('math.nope'))),
        ('operation stdlib module', ModuleNotFoundError, 'os.getcwd', lambda: resolve_operation(record('os.getcwd'))),
        ('operation fixture attribute', LookupError, 'pets.nope', lambda: resolve_operation(record('nope', 'pets'), mods)),
        ('operation fixture not callable', TypeError, 'pets.not_callable',
         lambda: resolve_operation(record('pets.not_callable'), mods)),
        ('operation stdlib not callable', TypeError, 'math.pi', lambda: resolve_operation(record('math.pi'))),
        ('relative attribute', LookupError, 'api.pets.nope', lambda: resolve_relative('.pets.nope', 'api', mods)),
        ('relative module', ModuleNotFoundError, 'api.ghost.f', lambda: resolve_relative('.ghost.f', 'api', {})),
        ('relative bare', ModuleNotFoundError, 'api.ghost', lambda: resolve_relative('ghost', 'api', {})),
        ('relative not callable', TypeError, 'api.pets.not_callable',
         lambda: resolve_relative('.pets.not_callable', 'api', mods)),
    ]
    for label, exc, expected, fn in cases:
        expect_failure(label, exc, expected, fn)
    assert mods == snapshot
    assert resolve_from_fixtures(record('show', 'pets'), mods) is handler
    assert resolve_callable(record('pets.show'), mods) is handler
    assert resolve_many([record('pets.show'), record('show', 'api.pets')], mods) == [handler, handler]
    assert resolve_operation(record('math.sqrt'))(9) == 3
    assert resolve_operation(record('show', 'pets'), mods) is handler
    assert resolve_relative('.pets.show', 'api', mods) is handler


def controller_cases():
    from routekit import Controller, OperationRegistry, Route
    calls = []
    registry = OperationRegistry()
    registry.register('pets.show', lambda: calls.append('show') or 'shown')
    controller = Controller(registry)
    bare = Route('/bare', 'GET', 'nope', 'pets')
    dotted = Route('/dotted', 'POST', 'api.pets.nope', 'pets')
    controller.add_route(bare)
    controller.add_route(dotted)
    for route, expected in ((bare, 'pets.nope'), (dotted, 'api.pets.nope')):
        expect_failure('dispatch', LookupError, expected, lambda: controller.dispatch(route))
        expect_failure('dispatch with method', LookupError, expected,
                       lambda: controller.dispatch(route, method=route.method.lower()))
        expect_failure('dispatch_response', LookupError, expected, lambda: controller.dispatch_response(route))
        expect_failure('dispatch_request', LookupError, expected,
                       lambda: controller.dispatch_request(route.path, route.method.lower()))
    seen = []
    guarded = Controller(registry, adapter=lambda value: seen.append(value) or value)
    guarded.add_route(bare)
    expect_failure('adapter untouched', LookupError, 'pets.nope', lambda: guarded.dispatch_request('/bare', 'GET'))
    assert seen == [] and calls == []
    # Published behavior stays: method mismatch, unknown route and bad binding are not lookups of the id.
    raises(LookupError, lambda: controller.dispatch(bare, method='POST'))
    raises(LookupError, lambda: controller.dispatch_request('/missing', 'GET'))
    good = Route('/good', 'GET', 'show', 'pets')
    assert controller.dispatch(good) == 'shown'
    assert controller.dispatch_response(good).body == 'shown'
    raises(TypeError, lambda: controller.dispatch(good, query={'extra': 1}))
    assert calls == ['show', 'show']


def independent_failures():
    from routekit import OperationRegistry, resolve_callable
    registry = OperationRegistry()
    first = raises(LookupError, lambda: registry.resolve('a.b'))
    second = raises(LookupError, lambda: registry.resolve('c.d'))
    assert first.operation_id == 'a.b' and second.operation_id == 'c.d'
    err = raises(TypeError, lambda: resolve_callable(record('m.x'), {'m': SimpleNamespace(x=1)}))
    assert err.operation_id == 'm.x'
    err = raises(LookupError, lambda: resolve_callable(record('m.y'), {'m': SimpleNamespace(x=1)}))
    assert err.operation_id == 'm.y'


CASES = [
    ('registry paths', registry_cases),
    ('fixture resolution paths', fixture_cases),
    ('controller dispatch paths', controller_cases),
    ('independent failures', independent_failures),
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
print('future-1: lookup failures carry operation_id ok')
