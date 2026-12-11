JSON = 'application/json'


def raises(kind, call, *args):
    try:
        call(*args)
    except kind:
        return
    except Exception as error:  # noqa: BLE001
        raise AssertionError(f'expected {kind.__name__}, got {error!r}')
    raise AssertionError(f'expected {kind.__name__}')


def ranges(count, last='application/json'):
    """`count` distinct ranges; the last one is `last`, the others never match json."""
    return ', '.join([f'text/x{index};q=0.5' for index in range(count - 1)] + [last])


def pad_to(prefix, length):
    """A single range of exactly `length` characters."""
    filler = length - len(prefix)
    assert filler > 0
    return prefix + 'a' * filler


def main():
    from mediaforge import (SchemaRegistry, content_type_charset, format_content_type,
                            is_media_type_compatible, make_json_response, make_validated_response,
                            media_type_quality, negotiate_content_type, negotiate_headers,
                            parse_accept, parse_content_type, replace_content_type_parameters,
                            require_response_type, success_response)

    registry = SchemaRegistry()
    registry.register('Item', {'type': 'object', 'required': ['id'],
                               'properties': {'id': {'type': 'integer'}}})

    # the six ways to go over a limit
    exactly_ranges = ranges(16)
    exactly_length = pad_to('application/json;x=', 1024)
    exactly_params = 'application/json; a=1; b=2; c=3; q=0.5'
    quoted_commas = 'application/json; x="a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,q,r,s,t", ' + ranges(15)
    assert len(exactly_length) == 1024
    quoted_semicolons = 'application/json; x="a;b;c;d;e;f"; q=0.5'
    within = [exactly_ranges, exactly_length, exactly_params, quoted_commas, quoted_semicolons,
              ranges(1), 'application/json;q=1', '*/*', 'text/*;q=0.5, application/json;q=0.25']
    over = [
        ranges(17),
        ranges(40),
        pad_to('application/json;x=', 1025),
        pad_to('application/json;x=', 4000),
        'application/json; a=1; b=2; c=3; d=4; q=0.5',
        'application/json; a=1; a=2; a=3; a=4; a=5',
        'text/plain, application/json; a=1; b=2; c=3; d=4; e=5',
        'application/json; x="a;b;c;d;e;f"; q=0.5; a=1; b=2; c=3',
        ranges(16) + ', text/plain',
        ranges(17) + ';q=1',
    ]
    assert len(ranges(16).split(',')) == 16 and len(ranges(17).split(',')) == 17

    # --- every parsing consumer shares the same decision --------------------
    def operations(header):
        return [
            lambda: parse_accept(header),
            lambda: media_type_quality(JSON, header),
            lambda: negotiate_content_type([JSON, 'text/plain'], header),
            lambda: negotiate_headers([JSON, 'text/plain'], {'Accept': header}),
            lambda: negotiate_headers([JSON, 'text/plain'], {'aCcEpT': header, 'X-Other': '1'}),
            lambda: require_response_type([JSON], header),
            lambda: make_json_response({'ok': True}, header),
            lambda: success_response({'ok': True}, header),
            lambda: make_validated_response({'id': 1}, registry, 'Item', header),
        ]

    for header in over:
        for index, operation in enumerate(operations(header)):
            try:
                operation()
            except ValueError:
                pass
            else:
                raise AssertionError(f'operation {index} accepted over-limit header {header[:60]!r}')

    # within-limit headers are parsed in full and behave exactly as before
    for header in within:
        parsed = parse_accept(header)
        assert isinstance(parsed, list) and parsed, header
    assert len(parse_accept(exactly_ranges)) == 16
    assert parse_accept(exactly_ranges)[-1] == (JSON, 1.0)
    assert len(parse_accept(quoted_commas)) == 16
    assert parse_accept(exactly_params) == [(JSON, 0.5)]
    assert len(parse_accept(exactly_length)) == 1
    assert media_type_quality(JSON, exactly_ranges) == 1.0
    assert media_type_quality(JSON, exactly_params) == 0.5
    assert negotiate_content_type([JSON, 'text/plain'], exactly_ranges) == JSON
    assert negotiate_headers(['text/x3', JSON], {'ACCEPT': exactly_ranges}) == JSON
    assert negotiate_headers([JSON], {'accept': exactly_ranges}) == JSON
    assert negotiate_headers([JSON], {'Accept': quoted_commas}) == JSON
    assert require_response_type([JSON], exactly_params) == JSON
    assert make_json_response({'ok': True}, exactly_ranges) == (JSON, b'{"ok":true}')
    assert success_response({'ok': True}, exactly_params)[1]['Content-Type'] == JSON
    status, headers, body = make_validated_response({'id': 1}, registry, 'Item', exactly_length)
    assert (status, body) == (200, b'{"id":1}') and headers['Content-Length'] == '8'
    assert make_json_response({}, '*/*;q=0.3')[0] == JSON
    assert negotiate_content_type(['text/plain'], 'text/*;q=0.5, application/json;q=0.25') == 'text/plain'

    # None and blank headers mean */* and are never rejected
    assert parse_accept(None) == [('*/*', 1.0)]
    assert make_json_response({}, None)[0] == JSON

    # q = 0 and other canonical semantics are unchanged at the limit
    assert negotiate_content_type([JSON], ranges(15, JSON + ';q=0') + ', */*;q=0') is None
    assert media_type_quality('text/x14', ranges(16)) == 0.5

    # --- schema failures stay canonical and do not look at Accept ------------
    for header in over:
        status, headers, body = make_validated_response({'id': 'x'}, registry, 'Item', header)
        assert status == 400 and headers == {'Content-Type': JSON}, (status, headers)
        assert body == b'{"error":"field id must be integer"}', body
    raises(KeyError, make_validated_response, {}, registry, 'Missing', JSON)

    # --- earlier published behavior at the same call sites -------------------
    raises(ValueError, parse_accept, 'application/json;q=2')
    raises(ValueError, parse_accept, 'application/json;q=0.1234')
    raises(ValueError, parse_accept, 'nonsense')
    raises(ValueError, make_json_response, {}, 'text/plain')
    raises(ValueError, success_response, {}, 'text/plain')
    raises(ValueError, require_response_type, [JSON], 'text/plain')
    assert parse_accept('application/json;q=0.25, text/*') == [(JSON, 0.25), ('text/*', 1.0)]

    # --- only Accept is bounded: other media-type helpers keep any size -----
    many = 'text/plain; ' + '; '.join(f'p{index}=v{index}' for index in range(12))
    media, params = parse_content_type(many)
    assert media == 'text/plain' and len(params) == 12
    assert parse_content_type(format_content_type('text/plain', params)) == ('text/plain', params)
    assert replace_content_type_parameters(many, {'p0': None, 'extra': 'x'}).endswith('; extra=x')
    assert content_type_charset(many + '; charset=UTF8') == 'utf-8'

    print('future-3 ok')


if __name__ == '__main__':
    main()
