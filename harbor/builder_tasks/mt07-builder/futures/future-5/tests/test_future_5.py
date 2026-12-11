"""Future 5: RFC3339 string timestamps normalized by every Point time entry point."""

from datetime import datetime, timedelta, timezone

import pytest

from fluxslice import FluxTable, Point, TableList, WriteApi, parse_flux_csv


class Transport:
    def __init__(self):
        self.sent = []

    def send(self, payload):
        self.sent.append(payload)


UTC = timezone.utc
BASE = datetime(2024, 1, 1, tzinfo=UTC)


def tz(hours):
    return timezone(timedelta(hours=hours))


# (spelling, the datetime it denotes)
SPELLINGS = [
    ('2024-01-01T00:00:00Z', BASE),
    ('2024-01-01T00:00:00+00:00', BASE),
    ('2024-01-01T01:00:00+01:00', BASE),
    ('2023-12-31T19:00:00-05:00', BASE),
    ('2024-01-01T00:00:00.5Z', BASE + timedelta(milliseconds=500)),
    ('2024-01-01T05:30:00.123456+05:30', BASE + timedelta(microseconds=123456)),
    ('2024-01-01T00:00:00.000001Z', BASE + timedelta(microseconds=1)),
    ('2024-03-10T12:34:56Z', datetime(2024, 3, 10, 12, 34, 56, tzinfo=UTC)),
]
spelling = pytest.mark.parametrize('text,instant', SPELLINGS, ids=[s for s, _ in SPELLINGS])

BAD = [
    '', ' ', 'yesterday', '1704067200', '2024-01-01', '2024-01-01T00:00:00', '2024-01-01T00:00:00.123',
    '2024-01-01 00:00:00Z', '2024-01-01T00:00:00Z ', ' 2024-01-01T00:00:00Z',
    '2024-01-01T00:00:00+0100', '2024-01-01T00:00:00 +01:00', '2024-01-01T00:00:00.1234567Z',
    '2024-01-01T00:00:00.Z', '2024-13-01T00:00:00Z', '2024-02-30T00:00:00Z', '2024-01-01T24:00:00Z',
    '2024-01-01T00:60:00Z',
]
bad = pytest.mark.parametrize('text', BAD, ids=repr)


def base_point():
    return Point('m').tag('host', 'a').field('v', 1)


def reference(instant, precision='ns'):
    return base_point().time(instant, precision)


def record_values(time, field='v'):
    return {'_measurement': 'm', '_field': field, '_value': 1, '_time': time, 'host': 'a'}


def record(time, field='v'):
    return FluxTable.from_records([record_values(time, field)]).records[0]


def csv_table(time):
    text = '_measurement,_field,_value,_time,host\nm,v,1,%s,a\n' % time
    return TableList.from_csv(text)


def from_time(text, precision='ns'):
    return base_point().time(text, precision)


def from_dict(text, precision='ns'):
    return Point.from_dict({'measurement': 'm', 'tags': {'host': 'a'}, 'fields': {'v': 1},
                            'time': text, 'field_types': {}}, precision)


def from_record(text, precision='ns'):
    return Point.from_flux_record(record(text))


def from_records(text, precision='ns'):
    return Point.from_flux_records([record(text), record(text)])


def from_table_list(text, precision='ns'):
    [point] = TableList([FluxTable.from_records([record_values(text)])]).to_points()
    return point


def from_csv_import(text, precision='ns'):
    [point] = csv_table(text).to_points()
    return point


ENTRY = {'time': from_time, 'from_dict': from_dict, 'from_flux_record': from_record,
         'from_flux_records': from_records, 'to_points': from_table_list}
ENTRY_POINT = pytest.mark.parametrize('build', list(ENTRY.values()), ids=list(ENTRY))


@ENTRY_POINT
@spelling
def test_string_is_normalized_to_the_datetime_it_denotes(build, text, instant):
    point = build(text)
    assert point.to_dict() == reference(instant).to_dict()
    assert point.to_line_protocol() == reference(instant).to_line_protocol()
    assert point.copy().to_dict() == point.to_dict()
    assert point.copy().to_line_protocol() == point.to_line_protocol()
    assert Point.from_dict(point.to_dict()).to_line_protocol() == point.to_line_protocol()


@pytest.mark.parametrize('precision', ['ns', 'us', 'ms', 's'])
@pytest.mark.parametrize('build', [from_time, from_dict], ids=['time', 'from_dict'])
@spelling
def test_every_precision_matches_the_datetime_line(build, text, instant, precision):
    point = build(text, precision)
    assert point.to_line_protocol() == reference(instant, precision).to_line_protocol()
    assert Point.from_dict(point.to_dict(), precision).to_line_protocol() == point.to_line_protocol()


def test_known_epoch_values():
    assert from_time('2024-01-01T00:00:00.5Z', 'ms').to_line_protocol() == 'm,host=a v=1i 1704067200500'
    assert from_time('2024-01-01T00:00:00.123456+00:00', 'us').to_line_protocol() == 'm,host=a v=1i 1704067200123456'
    assert from_time('2024-01-01T01:00:00+01:00', 's').to_line_protocol() == 'm,host=a v=1i 1704067200'
    assert from_dict('2023-12-31T19:00:00-05:00', 'ns').to_line_protocol() == 'm,host=a v=1i 1704067200000000000'
    assert from_csv_import('2024-01-01T00:00:00Z').to_line_protocol() == 'm,host=a v="1" 1704067200000000000'


@ENTRY_POINT
@bad
def test_malformed_strings_raise_value_error(build, text):
    with pytest.raises(ValueError):
        build(text)


def test_rejected_strings_leave_points_and_sources_unchanged():
    point = base_point().time(BASE + timedelta(seconds=5), 'ms')
    before = point.to_dict()
    line = point.to_line_protocol()
    for text in BAD:
        with pytest.raises(ValueError):
            point.time(text, 'us')
        assert point.to_dict() == before and point.to_line_protocol() == line
    source = record('nonsense')
    values = dict(source.values)
    with pytest.raises(ValueError):
        Point.from_flux_record(source)
    assert dict(source.values) == values
    tables = TableList([FluxTable.from_records([record_values('2024-01-01T00:00:00Z'), record_values('bad')])])
    with pytest.raises(ValueError):
        tables.to_points()
    assert [r.values['_time'] for r in tables[0].records] == ['2024-01-01T00:00:00Z', 'bad']


def test_csv_imported_tables_convert_and_reject_like_any_other_source():
    [point] = csv_table('2024-01-01T01:00:00+01:00').to_points()
    assert point.to_dict() == Point('m').tag('host', 'a').field('v', '1').time(BASE).to_dict()
    assert point.measurement == 'm' and point.tags == {'host': 'a'}
    with pytest.raises(ValueError):
        csv_table('2024-01-01').to_points()
    with pytest.raises(ValueError):
        csv_table('').to_points()


def test_none_and_unsupported_precision_keep_their_behavior():
    point = from_time('2024-01-01T00:00:00Z')
    assert point.time(None) is point
    assert point.to_dict() == base_point().to_dict()
    assert point.to_line_protocol() == 'm,host=a v=1i'
    before = base_point().time(BASE, 'ms')
    with pytest.raises(ValueError):
        before.time('2024-01-01T00:00:00Z', 'minutes')
    assert before.to_dict() == reference(BASE, 'ms').to_dict()
    assert before.to_line_protocol() == 'm,host=a v=1i 1704067200000'


def test_published_timestamp_forms_are_unchanged():
    assert base_point().time(42, 's').to_line_protocol().endswith(' 42')
    assert base_point().time(BASE, 'ms').to_line_protocol() == 'm,host=a v=1i 1704067200000'
    assert base_point().time(datetime(2024, 1, 1, 1, tzinfo=tz(1)), 's').to_line_protocol().endswith(' 1704067200')
    for value in (datetime(2024, 1, 1), True, 1.5, b'2024-01-01T00:00:00Z', 5.0):
        with pytest.raises(ValueError):
            base_point().time(value)
        with pytest.raises(ValueError):
            Point.from_dict({'measurement': 'm', 'tags': {}, 'fields': {'v': 1}, 'time': value, 'field_types': {}})
    parsed = parse_flux_csv('#datatype,string,long,string,string,dateTime:RFC3339,double\n'
                            '#group,false,false,false,false,false,false\n'
                            '#default,_result,,,,,\n'
                            'result,table,_measurement,_field,_time,_value\n'
                            ',0,m,v,2024-01-01T00:00:00Z,0.5\n')
    assert parsed.to_points()[0].to_dict() == Point('m').field('v', 0.5).time(BASE).to_dict()


def test_from_flux_records_compares_instants_not_spellings():
    same = [record('2024-01-01T00:00:00Z', 'a'), record('2024-01-01T00:00:00+00:00', 'b'),
            record('2024-01-01T01:00:00+01:00', 'c')]
    merged = Point.from_flux_records(same)
    assert merged.fields == {'a': 1, 'b': 1, 'c': 1}
    assert merged.to_dict() == Point('m').tag('host', 'a').field('a', 1).field('b', 1).field('c', 1).time(BASE).to_dict()
    with pytest.raises(ValueError):
        Point.from_flux_records([record('2024-01-01T00:00:00Z', 'a'), record('2024-01-01T00:00:01Z', 'b')])
    with pytest.raises(ValueError):
        Point.from_flux_records([record('2024-01-01T00:00:00Z', 'a'), record('2024-01-01T00:00:00', 'b')])


def test_string_and_datetime_points_are_interchangeable_for_the_writer():
    text = '2024-01-01T01:00:00.25+01:00'
    expected = reference(BASE + timedelta(milliseconds=250)).to_line_protocol().encode() + b'\n'
    for build in ENTRY.values():
        transport = Transport()
        WriteApi(transport).write(build(text))
        assert transport.sent == [expected]
    transport = Transport()
    writer = WriteApi(transport, batch_size=3)
    writer.write_points([from_dict(text), from_time(text)])
    writer.write_points(csv_table(text).to_points())
    writer.close()
    csv_line = b'm,host=a v="1" 1704067200250000000\n'
    assert b''.join(transport.sent) == expected * 2 + csv_line
