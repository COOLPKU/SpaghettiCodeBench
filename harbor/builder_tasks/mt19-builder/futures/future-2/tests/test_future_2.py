import copy
import json

SCHEMA = {
    'type': 'object',
    'required': ['team', 'user'],
    'additionalProperties': False,
    'properties': {
        'team': {'type': 'string', 'minLength': 2},
        'meta': {'type': 'object'},
        'user': {
            'type': 'object',
            'required': ['id'],
            'additionalProperties': False,
            'properties': {
                'id': {'type': 'integer', 'minimum': 1},
                'name': {'type': 'string', 'minLength': 2},
                'address': {
                    'type': 'object',
                    'required': ['zip'],
                    'properties': {
                        'zip': {'type': 'string', 'pattern': '^[0-9]+$'},
                        'tags': {'maxItems': 1},
                    },
                },
            },
        },
    },
}

BOX = {'type': 'object', 'properties': {'box': {'type': 'object', 'additionalProperties': False}}}
DEEP = {'type': 'object', 'properties': {'a': {'type': 'object', 'properties': {
    'b': {'type': 'object', 'properties': {'c': {'type': 'object', 'required': ['d'],
                                                  'properties': {'d': {'type': 'integer'}}}}}}}}}

CASES = [
    # valid
    ({'team': 'ab', 'user': {'id': 1}}, []),
    ({'team': 'ab', 'user': {'id': 1, 'name': 'Ada', 'address': {'zip': '123', 'tags': [1]}}}, []),
    ({'team': 'ab', 'user': {'id': 1}, 'meta': {'anything': [1, {'x': None}]}}, []),
    # inner required / unknown / property diagnostics carry the dotted path
    ({'team': 'ab', 'user': {}}, ['missing required field: user.id']),
    ({'team': 'ab', 'user': {'id': 0, 'name': 'x', 'extra': 1}},
     ['unknown field: user.extra', 'field user.id is below minimum', 'field user.name is too short']),
    ({'team': 'ab', 'user': {'id': True}}, ['field user.id must be integer']),
    ({'team': 'ab', 'user': {'id': 1, 'address': {}}}, ['missing required field: user.address.zip']),
    ({'team': 'ab', 'user': {'id': 1, 'address': {'zip': 5, 'tags': [1, 2]}}},
     ['field user.address.zip must be string', 'field user.address.tags has too many items']),
    ({'team': 'ab', 'user': {'id': 1, 'address': {'zip': 'x1'}}}, ['field user.address.zip does not match pattern']),
    # a non-object under an object property: one diagnostic, no inner checks
    ({'team': 'ab', 'user': []}, ['field user must be object']),
    ({'team': 'ab', 'user': 'x'}, ['field user must be object']),
    ({'team': 'ab', 'user': None}, ['field user must be object']),
    ({'team': 'ab', 'user': True}, ['field user must be object']),
    ({'team': 'ab', 'user': 3}, ['field user must be object']),
    ({'team': 'ab', 'user': {'id': 1, 'address': 'x'}}, ['field user.address must be object']),
    ({'team': 'ab', 'user': {'id': 1}, 'meta': 5}, ['field meta must be object']),
    # an absent nested object is only the parent's required
    ({'team': 'ab'}, ['missing required field: user']),
    # order: own diagnostics first, then keys in value order, nested right after the key
    ({'user': {'name': 'x'}, 'team': 'a', 'meta': 5},
     ['missing required field: user.id', 'field user.name is too short',
      'field team is too short', 'field meta must be object']),
    ({'meta': 5, 'team': 'a', 'user': {'name': 'x'}},
     ['field meta must be object', 'field team is too short',
      'missing required field: user.id', 'field user.name is too short']),
    ({'zzz': 1, 'user': {}}, ['missing required field: team', 'unknown field: zzz',
                              'missing required field: user.id']),
]


def schema_cases():
    yield SCHEMA, CASES
    yield BOX, [({'box': {}}, []), ({'box': {'a': 1, 'b': 2}}, ['unknown field: box.a', 'unknown field: box.b']),
                ({'box': 1}, ['field box must be object']), ({}, [])]
    yield DEEP, [({'a': {'b': {'c': {'d': 1}}}}, []), ({'a': {'b': {'c': {}}}}, ['missing required field: a.b.c.d']),
                 ({'a': {'b': {'c': {'d': 'x'}}}}, ['field a.b.c.d must be integer']),
                 ({'a': {'b': {'c': 7}}}, ['field a.b.c must be object']), ({'a': {}}, [])]


def raises(kind, call, *args):
    try:
        call(*args)
    except kind:
        return
    except Exception as error:  # noqa: BLE001
        raise AssertionError(f'expected {kind.__name__}, got {error!r}')
    raise AssertionError(f'expected {kind.__name__}')


def main():
    from mediaforge import (SchemaRegistry, example_from_schema, make_validated_response,
                            parse_json_request, validate)

    for schema, cases in schema_cases():
        registry = SchemaRegistry()
        registry.register('S', schema)
        for value, expected in cases:
            frozen_value, frozen_schema = copy.deepcopy(value), copy.deepcopy(schema)
            assert validate(value, schema) == expected, (value, validate(value, schema))
            assert value == frozen_value and schema == frozen_schema, 'inputs mutated'
            assert registry.validate('S', value) == expected, (value, registry.validate('S', value))

            body = json.dumps(value).encode('utf-8')
            if expected:
                raises(ValueError, parse_json_request, body, 'application/json', registry, 'S')
                raises(ValueError, parse_json_request, body.decode('utf-8'), 'application/problem+json', registry, 'S')
            else:
                assert parse_json_request(body, 'application/json', registry, 'S') == value
                assert parse_json_request(body.decode('utf-8'), 'application/vnd.x+json', registry, 'S') == value

            status, headers, data = make_validated_response(value, registry, 'S', 'application/json')
            if expected:
                assert status == 400, (value, status)
                assert headers == {'Content-Type': 'application/json'}, headers
                assert data == json.dumps({'error': '; '.join(expected)}, separators=(',', ':')).encode('utf-8'), data
            else:
                assert status == 200, (value, status)
                assert data == json.dumps(value, separators=(',', ':'), ensure_ascii=False).encode('utf-8'), data
                assert headers['Content-Type'] == 'application/json'
                assert headers['Content-Length'] == str(len(data))

    # root rules unchanged
    assert validate([], SCHEMA) == ['expected object']
    assert validate('x', SCHEMA) == ['expected object']
    assert validate({'x': 1}, {'type': 'object', 'properties': {'x': {'type': 'object'}}}) == ['field x must be object']
    registry = SchemaRegistry()
    registry.register('S', SCHEMA)
    assert registry.validate('S', []) == ['expected object']
    raises(KeyError, registry.validate, 'Missing', {})
    raises(KeyError, make_validated_response, {}, registry, 'Missing', 'application/json')
    raises(ValueError, registry.register, 'S', SCHEMA)
    raises((TypeError, ValueError), registry.register, 'T', [])
    raises(ValueError, parse_json_request, b'{', 'application/json', registry, 'S')
    raises(ValueError, parse_json_request, b'{}', 'text/plain', registry, 'S')

    # flat behavior is unchanged
    flat = {'type': 'object', 'required': ['n'], 'properties': {'n': {'type': 'integer'}, 's': {'enum': ['a']}}}
    assert validate({'s': 'b', 'n': True}, flat) == ['field s is not an allowed value', 'field n must be integer']
    assert validate({'n': 1}, flat) == []

    # example_from_schema builds nested objects that validate cleanly
    plain = {'type': 'object', 'required': ['user'], 'properties': {'user': {
        'type': 'object', 'required': ['id'], 'additionalProperties': False,
        'properties': {'id': {'type': 'integer'}, 'tags': {'type': 'array'},
                       'address': {'type': 'object', 'properties': {'zip': {'type': 'string'}}}}}}}
    example = example_from_schema(plain)
    assert example == {'user': {'id': 0, 'tags': [], 'address': {'zip': ''}}}, example
    assert validate(example, plain) == []
    assert SchemaRegistry().register('P', plain).validate('P', example) == []

    # nested schemas are stored and returned as independent copies
    local = copy.deepcopy(SCHEMA)
    registry = SchemaRegistry()
    registry.register('L', local)
    local['properties']['user']['required'].clear()
    registry.get('L')['properties']['user']['required'].clear()
    assert registry.validate('L', {'team': 'ab', 'user': {}}) == ['missing required field: user.id']
    assert registry.get('L') == SCHEMA

    print('future-2 ok')


if __name__ == '__main__':
    main()
