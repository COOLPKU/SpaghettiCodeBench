VND = 'application/vnd.api+json'
JSON = 'application/json'
ITEM = {'type': 'object', 'properties': {'id': {'type': 'integer'}},
        'required': ['id'], 'additionalProperties': False}


def raises(kind, call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except kind:
        return
    except Exception as error:  # noqa: BLE001 - report the wrong type
        raise AssertionError(f'expected {kind.__name__}, got {error!r}')
    raise AssertionError(f'expected {kind.__name__}')


def main():
    from mediaforge import (SchemaRegistry, make_json_response,
                            make_validated_response, success_response)

    value = {'name': 'é', 'n': [1, 2]}
    body = '{"name":"é","n":[1,2]}'.encode('utf-8')

    both = (VND, JSON)

    # --- offers, table-driven over both response helpers -------------------
    table = [
        (both, None, VND),
        (both, '*/*', VND),
        (both, JSON, JSON),
        (both, VND, VND),
        (both, 'application/*+json', VND),
        (both, 'application/*', VND),
        (both, 'application/*+json, application/json', JSON),
        (both, 'application/json;q=0.4, ' + VND + ';q=0.8', VND),
        (both, VND + ';q=0.3, application/json;q=0.3', VND),
        (both, VND + ';q=0, */*', JSON),
        (both, JSON + ';q=0, */*', VND),
        ((JSON, VND), '*/*', JSON),
        ((JSON, VND), VND + ';q=0.5, */*;q=0.4', VND),
        ([VND], '*/*', VND),
        ([VND, 'application/problem+json', JSON], 'application/problem+json', 'application/problem+json'),
        ([VND, 'text/plain'], 'text/*', 'text/plain'),
    ]
    for offers, accept, wanted in table:
        selected, data = make_json_response(value, accept, offers)
        assert selected == wanted, (offers, accept, selected)
        assert data == body, (offers, accept, data)
        status, headers, data = success_response(value, accept, offers)
        assert status == 200, (offers, accept, status)
        assert headers['Content-Type'] == wanted, (offers, accept, headers)
        assert headers['Content-Length'] == str(len(body)), headers
        assert data == body, (offers, accept, data)
        # the keyword form is the same call
        assert make_json_response(value, accept, offers=offers)[0] == wanted
        assert success_response(value, accept, offers=offers)[1]['Content-Type'] == wanted

    # nothing acceptable: the canonical ValueError, for both helpers
    for accept in ('text/plain', VND + ';q=0', VND + ';q=0, ' + JSON + ';q=0',
                   'application/xml, image/*'):
        raises(ValueError, make_json_response, value, accept, both)
        raises(ValueError, success_response, value, accept, both)

    # default offers behave exactly as before
    assert make_json_response({'ok': True}, '*/*') == (JSON, b'{"ok":true}')
    assert make_json_response({'ok': True}, None) == (JSON, b'{"ok":true}')
    assert success_response({}, JSON)[1]['Content-Type'] == JSON
    assert success_response({}, JSON)[1]['Content-Length'] == '2'
    raises(ValueError, make_json_response, {}, VND)
    raises(ValueError, success_response, {}, VND)
    raises(ValueError, make_json_response, {}, 'text/plain')
    raises(ValueError, make_json_response, {}, 'application/json;q=2')

    # --- offers validation happens before negotiation --------------------
    bad_values = [[], (), ['*/*'], ['application/*'], [JSON, 'text/*'],
                  [JSON + '; charset=utf-8'], ['nonsense'], [''], [JSON, 'text/plain;q=1']]
    for offers in bad_values:
        for accept in ('*/*', JSON, None):
            raises(ValueError, make_json_response, {}, accept, offers)
            raises(ValueError, success_response, {}, accept, offers)
    bad_types = [JSON, 5, None, [5], [JSON, None], [b'application/json'], [['a/b']]]
    for offers in bad_types:
        for accept in ('*/*', 'text/plain'):
            raises(TypeError, make_json_response, {}, accept, offers)
            raises(TypeError, success_response, {}, accept, offers)

    # --- per-schema media type through the registry ----------------------
    reg = SchemaRegistry()
    assert reg.register('Item', ITEM, media_type='application/vnd.item+json') is reg
    assert reg.register('Plain', ITEM) is reg
    assert reg.register('Same', ITEM, media_type=JSON) is reg
    assert reg.media_type('Item') == 'application/vnd.item+json'
    assert reg.media_type('Plain') is None
    assert reg.media_type('Same') == JSON
    raises(KeyError, reg.media_type, 'Missing')
    assert reg.get('Item') == ITEM and reg.get('Plain') == ITEM
    assert reg.validate('Item', {'id': 1}) == []
    assert reg.validate('Item', {}) == ['missing required field: id']
    other = SchemaRegistry()
    other.register('Item', ITEM)
    assert other.media_type('Item') is None  # no state shared between registries

    item = {'id': 7}
    item_body = b'{"id":7}'
    cases = [
        ('Item', None, 'application/vnd.item+json'),
        ('Item', '*/*', 'application/vnd.item+json'),
        ('Item', JSON, JSON),
        ('Item', 'application/vnd.item+json', 'application/vnd.item+json'),
        ('Item', 'application/*+json', 'application/vnd.item+json'),
        ('Item', 'application/*+json, application/json', JSON),
        ('Item', 'application/vnd.item+json;q=0.2, application/json;q=0.9', JSON),
        ('Item', 'application/vnd.item+json;q=0.9, application/json;q=0.2', 'application/vnd.item+json'),
        ('Item', 'application/vnd.item+json;q=0, */*', JSON),
        ('Plain', None, JSON),
        ('Plain', '*/*', JSON),
        ('Plain', 'application/*+json, application/json;q=0.1', JSON),
        ('Same', '*/*', JSON),
    ]
    for name, accept, wanted in cases:
        status, headers, data = make_validated_response(item, reg, name, accept)
        assert status == 200, (name, accept, status)
        assert headers['Content-Type'] == wanted, (name, accept, headers)
        assert headers['Content-Length'] == str(len(item_body)), headers
        assert data == item_body, (name, accept, data)
    for name, accept in (('Item', 'text/plain'), ('Item', 'application/xml'),
                         ('Plain', 'application/vnd.item+json'),
                         ('Item', 'application/json;q=0, application/vnd.item+json;q=0'),
                         ('Same', 'text/plain')):
        raises(ValueError, make_validated_response, item, reg, name, accept)
    raises(KeyError, make_validated_response, item, reg, 'Missing', JSON)

    # invalid values keep the canonical 400 and never consult accept
    for name in ('Item', 'Plain'):
        for accept in (None, JSON, 'application/vnd.item+json', 'text/plain'):
            status, headers, data = make_validated_response({'id': 'x'}, reg, name, accept)
            assert status == 400, (name, accept, status)
            assert headers == {'Content-Type': JSON}, headers
            assert data == b'{"error":"field id must be integer"}', data
    assert make_validated_response({}, reg, 'Item', 'text/plain')[2] == (
        b'{"error":"missing required field: id"}')

    # --- register validation is atomic and keeps earlier errors ----------
    reg = SchemaRegistry()
    for bad, kind in (('*/*', ValueError), ('application/*', ValueError),
                      ('nonsense', ValueError), ('', ValueError),
                      (JSON + '; charset=utf-8', ValueError),
                      (5, TypeError), ([JSON], TypeError), (b'application/json', TypeError)):
        raises(kind, reg.register, 'A', ITEM, media_type=bad)
        raises(KeyError, reg.get, 'A')
        raises(KeyError, reg.media_type, 'A')
    assert reg.register('A', ITEM, media_type=VND) is reg  # name was not burnt
    assert reg.media_type('A') == VND
    raises(ValueError, reg.register, 'A', {'type': 'object'}, media_type=JSON)
    raises(ValueError, reg.register, 'A', ITEM)
    assert reg.media_type('A') == VND and reg.get('A') == ITEM
    raises((TypeError, ValueError), reg.register, 'B', [], media_type=JSON)
    raises(KeyError, reg.get, 'B')
    raises(KeyError, reg.media_type, 'B')
    assert reg.register('B', ITEM) is reg and reg.media_type('B') is None

    # schema isolation still holds with a media type attached
    local = {'type': 'object', 'required': ['id']}
    reg = SchemaRegistry()
    reg.register('L', local, media_type=VND)
    local['required'].clear()
    reg.get('L')['required'].clear()
    assert reg.validate('L', {}) == ['missing required field: id']

    print('future-1 ok')


if __name__ == '__main__':
    main()
