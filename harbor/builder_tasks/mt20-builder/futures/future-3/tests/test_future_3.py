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


def item(id: int, qty: int = 1, price: float = 0.0, note: str = '', raw=None):
    CALLS.append(('item', id))
    return (id, qty, price, note, raw)


def plain(a, b):
    CALLS.append(('plain', a))
    return (a, b)


def spread(**extra):
    CALLS.append(('spread',))
    return extra


def types(values):
    return tuple(type(v) for v in values)


def coerce_binding_cases():
    from routekit import coerce_binding
    values = {'id': '7', 'qty': '2', 'price': '1.5', 'note': '9', 'raw': '5'}
    snapshot = dict(values)
    result = coerce_binding(item, values)
    assert result == {'id': 7, 'qty': 2, 'price': 1.5, 'note': '9', 'raw': '5'}, result
    assert types((result['id'], result['qty'], result['price'], result['note'], result['raw'])) == (int, int, float, str, str)
    assert values == snapshot and result is not values
    # Only str values are converted; other values and names pass through untouched.
    other = {'id': 3, 'qty': 2.5, 'price': 4, 'note': None, 'extra': '8'}
    out = coerce_binding(item, other)
    assert out == other and types(out.values()) == types(other.values())
    assert coerce_binding(item, {}) == {}
    assert coerce_binding(plain, {'a': '1', 'b': '2'}) == {'a': '1', 'b': '2'}
    assert coerce_binding(spread, {'x': '1'}) == {'x': '1'}
    assert coerce_binding(item, {'id': ' 12 '})['id'] == 12
    # Conversion failures are ValueError and leave the input alone.
    for bad in ({'id': 'abc'}, {'id': ''}, {'id': '1.5'}, {'id': '3', 'price': 'x'}):
        raises(ValueError, lambda: coerce_binding(item, bad))


def make_controller(**options):
    from routekit import Controller, OperationRegistry, adapt_response
    registry = OperationRegistry()
    registry.register('shop.item', item)
    registry.register('shop.plain', plain)
    registry.register('shop.spread', spread)
    adapted = []
    controller = Controller(registry, adapter=lambda value: adapted.append(value) or adapt_response(value), **options)
    return controller, adapted


def routes():
    from routekit import Route
    return (
        Route('/items/{id}', 'GET', 'item', 'shop', ('id',)),
        Route('/dotted/{id}', 'GET', 'shop.item', 'other', ('id',)),
        Route('/plain', 'POST', 'plain', 'shop'),
        Route('/spread', 'GET', 'spread', 'shop'),
        Route('/query', 'GET', 'item', 'shop'),
    )


def dispatch_matrix():
    controller, adapted = make_controller(coerce_types=True)
    by_path = {r.path: r for r in routes()}
    for route in by_path.values():
        controller.add_route(route)
    item_route, dotted_route = by_path['/items/{id}'], by_path['/dotted/{id}']
    request = {'path': {'id': '7'}, 'query': {'qty': '2', 'raw': '5'}, 'body': {'price': '1.5', 'note': '9'}}
    snapshot = {k: dict(v) for k, v in request.items()}
    expected = (7, 2, 1.5, '9', '5')
    for route in (item_route, dotted_route):
        got = controller.dispatch(route, **request)
        assert got == expected and types(got) == (int, int, float, str, str), got
        got = controller.dispatch(route, method=route.method.lower(), **request)
        assert got == expected
        assert controller.dispatch_response(route, **request).body == expected
        assert types(controller.dispatch_response(route, **request).body) == (int, int, float, str, str)
    got = controller.dispatch_request('/query', 'get', query={'id': '7', 'qty': '2', 'raw': '5'}, body={'price': '1.5', 'note': '9'}).body
    assert got == expected and types(got) == (int, int, float, str, str)
    # Each source is converted on its own: path-only, query-only, body-only.
    assert controller.dispatch(item_route, path={'id': '4'}) == (4, 1, 0.0, '', None)
    assert controller.dispatch(dotted_route, path={'id': '4'}, query={'qty': '6'}) == (4, 6, 0.0, '', None)
    assert controller.dispatch(item_route, path={'id': '4'}, body={'price': '2'}) == (4, 1, 2.0, '', None)
    assert types(controller.dispatch(item_route, path={'id': '4'}, body={'price': '2'})) == (int, int, float, str, type(None))
    # Values that are not strings, unannotated parameters and **kwargs stay as supplied.
    assert controller.dispatch(item_route, path={'id': 4}, query={'qty': 2.5}) == (4, 2.5, 0.0, '', None)
    assert controller.dispatch(by_path['/plain'], query={'a': '1'}, body={'b': '2'}) == ('1', '2')
    assert controller.dispatch(by_path['/spread'], query={'x': '1'}) == {'x': '1'}
    assert request == snapshot, request
    assert adapted and all(isinstance(v, tuple) or isinstance(v, dict) for v in adapted)


def default_is_off():
    for options in ({}, {'coerce_types': False}):
        controller, _ = make_controller(**options)
        by_path = {r.path: r for r in routes()}
        controller.add_route(by_path['/items/{id}'])
        controller.add_route(by_path['/query'])
        got = controller.dispatch(by_path['/items/{id}'], path={'id': '7'}, query={'qty': '2'})
        assert got == ('7', '2', 0.0, '', None), got
        assert types(got)[:2] == (str, str)
        got = controller.dispatch_request('/query', 'GET', query={'id': '7'}).body
        assert got[0] == '7' and type(got[0]) is str


def error_contract():
    controller, adapted = make_controller(coerce_types=True)
    by_path = {r.path: r for r in routes()}
    for route in by_path.values():
        controller.add_route(route)
    item_route = by_path['/items/{id}']
    CALLS.clear()
    query_route = by_path['/query']
    bad_values = [
        {'path': {'id': 'seven'}},
        {'path': {'id': '7'}, 'query': {'qty': '2.5'}},
        {'path': {'id': '7'}, 'body': {'price': 'free'}},
    ]
    for request in bad_values:
        raises(ValueError, lambda: controller.dispatch(item_route, **request))
        raises(ValueError, lambda: controller.dispatch_response(item_route, **request))
    bad_requests = [
        {'query': {'id': 'seven'}},
        {'query': {'id': '7', 'qty': '2.5'}},
        {'query': {'id': '7'}, 'body': {'price': 'free'}},
    ]
    for request in bad_requests:
        raises(ValueError, lambda: controller.dispatch(query_route, **request))
        raises(ValueError, lambda: controller.dispatch_request('/query', 'GET', **request))
    assert CALLS == [] and adapted == [], (CALLS, adapted)
    # Signature validation still comes first: a missing or unexpected name is TypeError
    # even when another value could not be converted.
    raises(TypeError, lambda: controller.dispatch(by_path['/plain'], query={'a': 'x'}))
    raises(TypeError, lambda: controller.dispatch(by_path['/plain'], query={'a': '1', 'b': '2', 'c': '3'}))
    raises(TypeError, lambda: controller.dispatch(item_route, path={'id': 'bad'}, query={'zzz': '1'}))
    raises(TypeError, lambda: controller.dispatch_response(item_route, path={'id': 'bad'}, query={'zzz': '1'}))
    raises(TypeError, lambda: controller.dispatch_request('/query', 'GET', query={'id': 'bad', 'zzz': '1'}))
    raises(TypeError, lambda: controller.dispatch_request('/query', 'GET', query={'qty': 'bad'}))
    # Earlier published errors keep their types and precedence.
    raises(LookupError, lambda: controller.dispatch(item_route, method='POST', path={'id': 'bad'}))
    raises(LookupError, lambda: controller.dispatch_request('/nowhere', 'GET'))
    raises(KeyError, lambda: controller.dispatch(item_route, query={'qty': 'bad'}))
    from routekit import Route
    raises(LookupError, lambda: controller.dispatch(Route('/g', 'GET', 'ghost', 'shop')))
    assert CALLS == [] and adapted == []
    assert controller.dispatch(item_route, path={'id': '1'}) == (1, 1, 0.0, '', None)


CASES = [
    ('coerce_binding', coerce_binding_cases),
    ('dispatch matrix', dispatch_matrix),
    ('default is off', default_is_off),
    ('error contract', error_contract),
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
print('future-3: typed binding ok')
