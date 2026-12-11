import copy
import json

SCHEMA = {
    'type': 'object',
    'required': ['id'],
    'additionalProperties': False,
    'properties': {
        'id': {'type': 'integer'},
        'nick': {'type': ['string', 'null'], 'minLength': 2},
        'score': {'type': ['integer', 'null'], 'minimum': 0, 'maximum': 10},
        'flag': {'type': ['boolean', 'string']},
        'amount': {'type': ['number', 'string'], 'maxLength': 3},
        'solo': {'type': ['string']},
        'tri': {'type': ['string', 'integer', 'null']},
        'tag': {'type': ['string', 'null'], 'enum': ['a', 'b', None]},
        'code': {'type': ['string', 'null'], 'pattern': '^[A-Z]+$'},
    },
}

CASES = [
    ({'id': 1}, []),
    ({'id': 1, 'nick': None, 'score': None, 'flag': True, 'amount': 1.5, 'solo': 'x',
      'tri': None, 'tag': None, 'code': None}, []),
    ({'id': 1, 'nick': 'ab', 'score': 3, 'flag': 'yes', 'amount': 7, 'tri': 4, 'tag': 'a', 'code': 'AB'}, []),
    ({'id': 1, 'amount': 'abc', 'tri': 'text'}, []),
    ({'id': 1, 'nick': 'a'}, ['field nick is too short']),
    ({'id': 1, 'nick': 5}, ['field nick must be string or null']),
    ({'id': 1, 'nick': False}, ['field nick must be string or null']),
    ({'id': 1, 'nick': []}, ['field nick must be string or null']),
    ({'id': 1, 'score': True}, ['field score must be integer or null']),
    ({'id': 1, 'score': 'x'}, ['field score must be integer or null']),
    ({'id': 1, 'score': 1.5}, ['field score must be integer or null']),
    ({'id': 1, 'score': -1}, ['field score is below minimum']),
    ({'id': 1, 'score': 11}, ['field score is above maximum']),
    ({'id': 1, 'score': -5.5}, ['field score must be integer or null', 'field score is below minimum']),
    ({'id': 1, 'flag': 1}, ['field flag must be boolean or string']),
    ({'id': 1, 'flag': None}, ['field flag must be boolean or string']),
    ({'id': 1, 'amount': 'abcd'}, ['field amount is too long']),
    ({'id': 1, 'amount': True}, ['field amount must be number or string']),
    ({'id': 1, 'amount': None}, ['field amount must be number or string']),
    ({'id': 1, 'solo': 5}, ['field solo must be string']),
    ({'id': 1, 'solo': None}, ['field solo must be string']),
    ({'id': 1, 'tri': 1.5}, ['field tri must be string or integer or null']),
    ({'id': 1, 'tri': True}, ['field tri must be string or integer or null']),
    ({'id': 1, 'tag': 'c'}, ['field tag is not an allowed value']),
    ({'id': 1, 'tag': 5}, ['field tag must be string or null', 'field tag is not an allowed value']),
    ({'id': 1, 'code': 'abc'}, ['field code does not match pattern']),
    ({'id': 1, 'code': 7}, ['field code must be string or null']),
    ({'tri': [], 'nick': 3, 'id': 'x'},
     ['field tri must be string or integer or null', 'field nick must be string or null',
      'field id must be integer']),
    ({'nick': 3}, ['missing required field: id', 'field nick must be string or null']),
    ({'id': 1, 'zz': 1}, ['unknown field: zz']),
]

EXAMPLE_SCHEMA = {
    'type': 'object',
    'properties': {
        'a': {'type': ['null', 'string']},
        'b': {'type': ['integer', 'null']},
        'c': {'type': ['string', 'null']},
        'd': {'type': ['boolean', 'string']},
        'e': {'type': ['number', 'null']},
        'f': {'type': ['string', 'null'], 'example': 'ex'},
        'g': {'type': ['string', 'integer'], 'enum': [7, 'x']},
        'h': {'type': ['string']},
        'i': {'type': 'integer'},
    },
}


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

    registry = SchemaRegistry()
    registry.register('S', SCHEMA)

    for value, expected in CASES:
        frozen_value, frozen_schema = copy.deepcopy(value), copy.deepcopy(SCHEMA)
        assert validate(value, SCHEMA) == expected, (value, validate(value, SCHEMA))
        assert value == frozen_value and SCHEMA == frozen_schema, 'inputs mutated'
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

    # root rules and registry errors are unchanged
    assert validate([], SCHEMA) == ['expected object']
    assert registry.validate('S', []) == ['expected object']
    raises(KeyError, registry.validate, 'Missing', {})
    raises(KeyError, make_validated_response, {}, registry, 'Missing', 'application/json')
    raises(ValueError, registry.register, 'S', SCHEMA)
    raises((TypeError, ValueError), registry.register, 'T', [])
    raises(ValueError, parse_json_request, b'{', 'application/json', registry, 'S')
    raises(ValueError, parse_json_request, b'{"id": 1}', 'text/plain', registry, 'S')

    # plain scalar types are unchanged
    plain = {'type': 'object', 'properties': {'id': {'type': 'integer'}, 'n': {'type': 'number'},
                                              'b': {'type': 'boolean'}, 'z': {'type': 'null'}}}
    assert validate({'id': True, 'n': True, 'b': 1, 'z': 0}, plain) == [
        'field id must be integer', 'field n must be number', 'field b must be boolean',
        'field z must be null']
    assert validate({'id': 1, 'n': 2, 'b': False, 'z': None}, plain) == []

    # the stored schema is an independent copy, list values included
    local = copy.deepcopy(SCHEMA)
    isolated = SchemaRegistry()
    isolated.register('L', local)
    local['properties']['nick']['type'].append('integer')
    local['properties']['nick']['type'].clear()
    isolated.get('L')['properties']['nick']['type'].clear()
    assert isolated.get('L') == SCHEMA
    assert isolated.validate('L', {'id': 1, 'nick': 5}) == ['field nick must be string or null']
    assert isolated.validate('L', {'id': 1, 'nick': None}) == []

    # example_from_schema picks the first listed type and validates
    example = example_from_schema(EXAMPLE_SCHEMA)
    assert example == {'a': None, 'b': 0, 'c': '', 'd': False, 'e': 0.0, 'f': 'ex',
                       'g': 7, 'h': '', 'i': 0}, example
    assert validate(example, EXAMPLE_SCHEMA) == []
    assert SchemaRegistry().register('E', EXAMPLE_SCHEMA).validate('E', example) == []
    assert example_from_schema({'type': 'string'}) == ''
    assert example_from_schema({'type': ['string', 'null'], 'example': None}) is None
    assert example_from_schema({'type': ['integer', 'null'], 'enum': [5]}) == 5
    assert example_from_schema({'type': 'object', 'properties': {'n': {'type': ['null', 'integer']}}}) == {'n': None}

    print('future-5 ok')


if __name__ == '__main__':
    main()
