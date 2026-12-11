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


def show(id=None, q=None):
    return ('shown', id, q)


def make_controller():
    from routekit import Controller, OperationRegistry
    registry = OperationRegistry()
    registry.register('shop.show', show)
    return Controller(registry)


def record(**changes):
    data = {'path': '/items/{id}', 'method': 'GET', 'operation_id': 'show',
            'controller_module': 'shop', 'path_parameters': ['id']}
    data.update(changes)
    return data


def route_to_dict():
    from routekit import Route
    route = Route('/items/{id}', 'get', 'show', 'shop', ['id'])
    assert route.to_dict() == record()
    data = route.to_dict()
    assert type(data['path_parameters']) is list
    data['path_parameters'].append('tampered')
    data['path'] = 'changed'
    assert route.path_parameters == ('id',) and route.path == '/items/{id}'
    assert route.to_dict() == record()
    assert Route('/x', 'POST', 'shop.show', 'ignored').to_dict() == {
        'path': '/x', 'method': 'POST', 'operation_id': 'shop.show',
        'controller_module': 'ignored', 'path_parameters': []}


def route_from_dict():
    from routekit import Route
    base = Route('/items/{id}', 'GET', 'show', 'shop', ('id',))
    assert Route.from_dict(record()) == base
    assert Route.from_dict(base.to_dict()) == base
    # Normalization is the canonical Route normalization.
    lower = Route.from_dict(record(method='get', path_parameters=('id',)))
    assert lower == base and lower.method == 'GET' and lower.path_parameters == ('id',)
    omitted = record()
    del omitted['path_parameters']
    assert Route.from_dict(omitted) == Route('/items/{id}', 'GET', 'show', 'shop')
    assert Route.from_dict(omitted).path_parameters == ()
    # The input mapping is never mutated.
    data = record()
    snapshot = {k: (list(v) if isinstance(v, list) else v) for k, v in data.items()}
    Route.from_dict(data)
    assert data == snapshot
    for key in ('path', 'method', 'operation_id', 'controller_module'):
        broken = record()
        del broken[key]
        raises(ValueError, lambda: Route.from_dict(broken))
    raises(ValueError, lambda: Route.from_dict(record(extra=1)))
    raises(ValueError, lambda: Route.from_dict(record(path_parameters=['id', 'id'])))
    raises(ValueError, lambda: Route.from_dict(record(path_parameters=['other'])))
    for bad in (None, 'route', [('path', '/')], 7):
        raises(ValueError, lambda: Route.from_dict(bad))
    # Same validation as direct construction.
    raises(ValueError, lambda: Route('/items/{id}', 'GET', 'show', 'shop', ('id', 'id')))
    raises(ValueError, lambda: Route('/items', 'GET', 'show', 'shop', ('id',)))


ROUTES = [
    record(path='/b', method='POST', operation_id='shop.show', controller_module='x', path_parameters=[]),
    record(path='/a/{id}', method='GET'),
    record(path='/a/{id}', method='DELETE'),
    record(path='/c', method='get', path_parameters=[]),
]


def export_order_and_round_trip():
    from routekit import Route
    controller = make_controller()
    assert controller.export_routes() == []
    for data in ROUTES:
        controller.add_route(Route.from_dict(data))
    exported = controller.export_routes()
    assert type(exported) is list
    assert [(d['path'], d['method']) for d in exported] == [('/a/{id}', 'DELETE'), ('/a/{id}', 'GET'), ('/b', 'POST'), ('/c', 'GET')]
    assert exported == [route.to_dict() for route in controller.routes]
    exported.append('tampered')
    assert len(controller.export_routes()) == 4
    # load_routes(export_routes()) reproduces the controller.
    fresh = make_controller()
    assert fresh.load_routes(controller.export_routes()) == 4
    assert fresh.routes == controller.routes
    assert fresh.export_routes() == controller.export_routes()
    assert fresh.dispatch_request('/c', 'GET').body == ('shown', None, None)
    assert fresh.dispatch_request('/b', 'post', query={'id': 1}).body == ('shown', 1, None)
    assert fresh.dispatch(fresh.routes[1], path={'id': 5}) == ('shown', 5, None)


def load_into_populated_controller():
    from routekit import Route
    controller = make_controller()
    first = Route.from_dict(record(path='/first', path_parameters=[]))
    controller.add_route(first)
    assert controller.load_routes(iter([record(path='/second', path_parameters=[])])) == 1
    assert controller.load_routes([]) == 0
    assert [r.path for r in controller.routes] == ['/first', '/second']
    assert first in controller.routes
    assert controller.dispatch_request('/second', 'GET').body == ('shown', None, None)
    # Published duplicate handling by add_route is unchanged.
    raises(ValueError, lambda: controller.add_route(Route('/first', 'get', 'show', 'shop')))
    assert len(controller.routes) == 2


def load_is_all_or_nothing():
    from routekit import Route
    controller = make_controller()
    controller.add_route(Route.from_dict(record(path='/kept', path_parameters=[])))
    before = controller.routes
    good = record(path='/new', path_parameters=[])
    bad_payloads = [
        ('duplicate of existing', [good, record(path='/kept', method='get', path_parameters=[])]),
        ('duplicate inside payload', [good, record(path='/dup', path_parameters=[]), record(path='/dup', method='get', path_parameters=[])]),
        ('invalid record last', [good, record(path='/other', path_parameters=['missing'])]),
        ('missing field', [good, {'path': '/x', 'method': 'GET'}]),
        ('unknown field', [good, record(path='/y', path_parameters=[], extra=True)]),
    ]
    for label, payload in bad_payloads:
        raises(ValueError, lambda: controller.load_routes(payload))
        assert controller.routes == before, (label, controller.routes)
        assert controller.export_routes() == [route.to_dict() for route in before], label
        raises(LookupError, lambda: controller.dispatch_request('/new', 'GET'))
    assert len(good) == 5 and good['path'] == '/new'
    assert controller.load_routes([good]) == 1
    assert controller.dispatch_request('/new', 'GET').body == ('shown', None, None)


CASES = [
    ('Route.to_dict', route_to_dict),
    ('Route.from_dict', route_from_dict),
    ('export order and round trip', export_order_and_round_trip),
    ('load into populated controller', load_into_populated_controller),
    ('load is all or nothing', load_is_all_or_nothing),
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
print('future-5: route serialization ok')
