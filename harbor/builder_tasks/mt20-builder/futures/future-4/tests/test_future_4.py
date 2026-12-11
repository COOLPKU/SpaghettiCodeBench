import sys
import traceback


def raises(exc, fn):
    try:
        fn()
    except exc as err:
        return err
    except BaseException as err:  # noqa: BLE001 - report the wrong error type
        raise AssertionError(f'expected {exc.__name__}, got {type(err).__name__}: {err}')
    raise AssertionError(f'expected {exc.__name__}, nothing was raised')


CALLS = []
ADAPTED = []


def show(id, qty=1):
    CALLS.append((id, qty))
    return ('shown', id, qty)


def build():
    from routekit import Controller, OperationRegistry, Route, adapt_response
    registry = OperationRegistry()
    registry.register('shop.show', show)
    controller = Controller(registry, adapter=lambda value: ADAPTED.append(value) or adapt_response(value))
    routes = {
        'bare': Route('/items/{id}', 'GET', 'show', 'shop', ('id',)),
        'dotted': Route('/other/{id}', 'POST', 'shop.show', 'ignored', ('id',)),
        'query': Route('/q', 'GET', 'show', 'shop'),
        'ghost': Route('/ghost', 'GET', 'ghost', 'shop'),
    }
    for route in routes.values():
        controller.add_route(route)
    return controller, routes


def dry_results():
    controller, routes = build()
    CALLS.clear(); ADAPTED.clear()
    request = {'path': {'id': 'p'}, 'query': {'id': 'q', 'qty': 'q2'}, 'body': {'id': 'b', 'qty': 'b2'}}
    snapshot = {k: dict(v) for k, v in request.items()}
    expected = {
        'bare': {'operation_id': 'shop.show', 'arguments': {'id': 'p', 'qty': 'b2'}},
        'dotted': {'operation_id': 'shop.show', 'arguments': {'id': 'p', 'qty': 'b2'}},
    }
    for name, want in expected.items():
        route = routes[name]
        direct = controller.dispatch(route, dry_run=True, **request)
        assert direct == want, (name, direct)
        assert controller.dispatch(route, dry_run=True, method=route.method.lower(), **request) == want
        response = controller.dispatch_response(route, dry_run=True, **request)
        assert response == want and type(response) is dict, (name, response)
    got = controller.dispatch_request('/q', 'get', dry_run=True, query={'id': 'x'}, body={'qty': 4})
    assert got == {'operation_id': 'shop.show', 'arguments': {'id': 'x', 'qty': 4}}, got
    assert type(got) is dict
    assert request == snapshot
    assert CALLS == [] and ADAPTED == [], (CALLS, ADAPTED)
    # The reported arguments are a fresh mapping owned by the caller.
    first = controller.dispatch(routes['query'], dry_run=True, query={'id': 1})
    first['arguments']['id'] = 'tampered'
    assert controller.dispatch(routes['query'], dry_run=True, query={'id': 1})['arguments'] == {'id': 1}
    assert CALLS == []


def real_dispatch_unchanged():
    controller, routes = build()
    CALLS.clear(); ADAPTED.clear()
    route = routes['bare']
    for options in ({}, {'dry_run': False}):
        assert controller.dispatch(route, path={'id': 1}, query={'qty': 2}, **options) == ('shown', 1, 2)
        response = controller.dispatch_response(route, path={'id': 1}, **options)
        assert response.body == ('shown', 1, 1) and response.status == 200
        assert controller.dispatch_request('/q', 'GET', query={'id': 3}, **options).body == ('shown', 3, 1)
    assert len(CALLS) == 6 and len(ADAPTED) == 4, (CALLS, ADAPTED)
    assert ADAPTED[0] == ('shown', 1, 1)


def errors_match_real_dispatch():
    controller, routes = build()
    CALLS.clear(); ADAPTED.clear()
    bare, query, ghost = routes['bare'], routes['query'], routes['ghost']
    # A valid dry run is not invoked; only then are the failure modes compared.
    assert controller.dispatch(query, dry_run=True, query={'id': 9})['arguments'] == {'id': 9}
    assert CALLS == []
    table = [
        # label, expected error, how to call the three entry points with extra options
        ('method mismatch', LookupError,
         lambda o: controller.dispatch(bare, method='POST', path={'id': 1}, **o),
         lambda o: controller.dispatch_response(bare, method='POST', path={'id': 1}, **o),
         lambda o: controller.dispatch_request('/q', 'POST', query={'id': 1}, **o)),
        ('unknown operation', LookupError,
         lambda o: controller.dispatch(ghost, **o),
         lambda o: controller.dispatch_response(ghost, **o),
         lambda o: controller.dispatch_request('/ghost', 'GET', **o)),
        ('missing declared path value', KeyError,
         lambda o: controller.dispatch(bare, query={'qty': 1}, **o),
         lambda o: controller.dispatch_response(bare, query={'qty': 1}, **o),
         None),
        ('missing argument', TypeError,
         lambda o: controller.dispatch(query, query={'qty': 1}, **o),
         lambda o: controller.dispatch_response(query, query={'qty': 1}, **o),
         lambda o: controller.dispatch_request('/q', 'GET', query={'qty': 1}, **o)),
        ('unexpected argument', TypeError,
         lambda o: controller.dispatch(query, query={'id': 1, 'zzz': 2}, **o),
         lambda o: controller.dispatch_response(query, query={'id': 1, 'zzz': 2}, **o),
         lambda o: controller.dispatch_request('/q', 'GET', query={'id': 1, 'zzz': 2}, **o)),
        ('unknown route', LookupError, None, None,
         lambda o: controller.dispatch_request('/nowhere', 'GET', **o)),
    ]
    for label, exc, *calls in table:
        for index, call in enumerate(calls):
            if call is None:
                continue
            raises(exc, lambda: call({}))
            raises(exc, lambda: call({'dry_run': True}))
    assert CALLS == [] and ADAPTED == [], (CALLS, ADAPTED)
    assert controller.dispatch(query, query={'id': 9}) == ('shown', 9, 1)
    assert CALLS == [(9, 1)]


CASES = [
    ('dry results', dry_results),
    ('real dispatch unchanged', real_dispatch_unchanged),
    ('errors match real dispatch', errors_match_real_dispatch),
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
print('future-4: dry-run dispatch ok')
