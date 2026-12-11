import copy
import json

SCHEMA = {
    'type': 'object',
    'required': ['id'],
    'additionalProperties': False,
    'properties': {
        'id': {'type': 'integer'},
        'tags': {'items': {'type': 'string', 'minLength': 2}, 'maxItems': 3},
        'scores': {'items': {'type': 'integer', 'minimum': 0, 'maximum': 10}},
        'codes': {'minItems': 1, 'items': {'type': 'string', 'pattern': '^[A-Z]+$'}},
        'kinds': {'items': {'enum': ['a', 'b', None]}},
        'ratios': {'items': {'type': 'number', 'minimum': 0}},
        'flags': {'items': {'type': 'boolean'}},
        'maybe': {'items': {'type': 'null'}},
        'short': {'items': {'type': 'string', 'maxLength': 2}},
        'plain': {'type': 'string', 'items': {'type': 'integer'}},
    },
}

CASES = [
    ({'id': 1}, []),
    ({'id': 1, 'tags': [], 'scores': [], 'codes': ['A'], 'kinds': [], 'ratios': [], 'flags': []}, []),
    ({'id': 1, 'tags': ['ab', 'cd'], 'scores': [0, 5, 10], 'codes': ['AB', 'C'], 'kinds': ['a', 'b', None],
      'ratios': [0, 0.5, 3], 'flags': [True, False], 'maybe': [None, None], 'short': ['', 'ab']}, []),
    # element violations carry the index in the field name
    ({'id': 1, 'tags': ['ok', 1, 'fine']}, ['field tags[1] must be string']),
    ({'id': 1, 'tags': ['a', 'bb']}, ['field tags[0] is too short']),
    ({'id': 1, 'tags': [None, 5]}, ['field tags[0] must be string', 'field tags[1] must be string']),
    ({'id': 1, 'scores': [1, 2, 11]}, ['field scores[2] is above maximum']),
    ({'id': 1, 'scores': [-1]}, ['field scores[0] is below minimum']),
    ({'id': 1, 'scores': [True, 1.5, '3']},
     ['field scores[0] must be integer', 'field scores[1] must be integer', 'field scores[2] must be integer']),
    ({'id': 1, 'scores': [1.5]}, ['field scores[0] must be integer']),
    ({'id': 1, 'scores': [-2.5]}, ['field scores[0] must be integer', 'field scores[0] is below minimum']),
    ({'id': 1, 'codes': ['AB', 'cd', 'EF', 'g1']},
     ['field codes[1] does not match pattern', 'field codes[3] does not match pattern']),
    ({'id': 1, 'codes': []}, ['field codes has too few items']),
    ({'id': 1, 'codes': [1]}, ['field codes[0] must be string']),
    ({'id': 1, 'kinds': ['a', 'c', None, 3]},
     ['field kinds[1] is not an allowed value', 'field kinds[3] is not an allowed value']),
    ({'id': 1, 'ratios': [True, -1, 2.5]}, ['field ratios[0] must be number', 'field ratios[1] is below minimum']),
    ({'id': 1, 'flags': [True, 0, None]}, ['field flags[1] must be boolean', 'field flags[2] must be boolean']),
    ({'id': 1, 'maybe': [None, 0, '']}, ['field maybe[1] must be null', 'field maybe[2] must be null']),
    ({'id': 1, 'short': ['abc', 'a', 'abcd']}, ['field short[0] is too long', 'field short[2] is too long']),
    # the list's own diagnostics come first, then the elements by index
    ({'id': 1, 'tags': ['a', 2, 'bb', 'c']},
     ['field tags has too many items', 'field tags[0] is too short', 'field tags[1] must be string',
      'field tags[3] is too short']),
    # properties keep the value's own key order and elements stay under their property
    ({'scores': [11], 'id': 'x', 'tags': [3]},
     ['field scores[0] is above maximum', 'field id must be integer', 'field tags[0] must be string']),
    ({'tags': [1], 'scores': [-1]}, ['missing required field: id', 'field tags[0] must be string',
                                     'field scores[0] is below minimum']),
    ({'id': 1, 'zz': [1]}, ['unknown field: zz']),
    # items is ignored for values that are not lists; other keywords still apply
    ({'id': 1, 'plain': 'x'}, []),
    ({'id': 1, 'plain': 5}, ['field plain must be string']),
    ({'id': 1, 'tags': 'abc'}, []),
    ({'id': 1, 'tags': {'a': 1}}, []),
    ({'id': 1, 'scores': 7}, []),
]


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

    # schemas without items keep their canonical behavior
    flat = {'type': 'object', 'properties': {'x': {'minItems': 1, 'maxItems': 2}, 'n': {'type': 'integer'}}}
    assert validate({'x': [], 'n': True}, flat) == ['field x has too few items', 'field n must be integer']
    assert validate({'x': [1, 2, 3]}, flat) == ['field x has too many items']
    assert validate({'x': [{'a': 1}, None, 'z']}, {'type': 'object', 'properties': {'x': {}}}) == []

    # items lives in the stored schema and is copied like everything else
    local = copy.deepcopy(SCHEMA)
    isolated = SchemaRegistry()
    isolated.register('L', local)
    local['properties']['tags']['items']['minLength'] = 100
    local['properties']['tags']['items'].clear()
    isolated.get('L')['properties']['tags']['items'].clear()
    assert isolated.get('L') == SCHEMA
    assert isolated.validate('L', {'id': 1, 'tags': ['a']}) == ['field tags[0] is too short']

    # examples stay [] for arrays and validate against their schema
    listed = {'type': 'object', 'required': ['tags'], 'properties': {
        'id': {'type': 'integer'}, 'tags': {'type': 'array', 'items': {'type': 'string', 'minLength': 2}}}}
    example = example_from_schema(listed)
    assert example == {'id': 0, 'tags': []}, example
    assert validate(example, listed) == []
    assert example_from_schema({'type': 'array', 'items': {'type': 'string'}}) == []
    assert validate({'id': 1, 'tags': ['a']}, listed) == ['field tags[0] is too short']

    print('future-4 ok')


if __name__ == '__main__':
    main()
