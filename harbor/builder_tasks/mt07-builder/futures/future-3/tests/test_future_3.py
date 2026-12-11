"""Future 3: tags= selection shared by from_flux_record, from_flux_records and to_points."""

from datetime import datetime, timezone

import pytest

from fluxslice import FluxTable, Point, TableList, WriteApi


class Transport:
    def __init__(self):
        self.sent = []

    def send(self, payload):
        self.sent.append(payload)


T0 = datetime(2024, 1, 1, tzinfo=timezone.utc)


def table(rows, table_id=0):
    return FluxTable.from_records(rows, table_id=table_id)


def row(field='usage', value=0.5, **extra):
    values = {'result': '_result', 'table': 0, '_measurement': 'cpu', '_field': field,
              '_value': value, '_time': T0, 'host': 'a', 'region': 'eu', 'core': '0'}
    values.update(extra)
    return values


def via_record(records, **kwargs):
    return [Point.from_flux_record(record, **kwargs) for record in records]


def via_records(records, **kwargs):
    return [Point.from_flux_records([record], **kwargs) for record in records]


def via_table_list(records, **kwargs):
    return TableList([table([dict(r.values) for r in records])]).to_points(**kwargs)


ENTRY_POINTS = {'from_flux_record': via_record,
                'from_flux_records': via_records,
                'to_points': via_table_list}
bridge = pytest.mark.parametrize('convert', list(ENTRY_POINTS.values()), ids=list(ENTRY_POINTS))


def records(*rows):
    return table(list(rows)).records


@bridge
def test_default_keeps_every_non_system_column_as_a_tag(convert):
    [point] = convert(records(row()))
    assert point.tags == {'host': 'a', 'region': 'eu', 'core': '0'}
    [again] = convert(records(row()), tags=None)
    assert again.to_dict() == point.to_dict()


@bridge
def test_only_listed_columns_become_tags_in_listed_order(convert):
    [point] = convert(records(row()), tags=['region', 'host'])
    assert point.tags == {'region': 'eu', 'host': 'a'}
    assert list(point.tags) == ['region', 'host']
    assert point.fields == {'usage': 0.5}
    assert point.measurement == 'cpu'
    assert point.to_line_protocol() == 'cpu,region=eu,host=a usage=0.5 1704067200000000000'
    [by_tuple] = convert(records(row()), tags=('core',))
    assert by_tuple.tags == {'core': '0'}


@bridge
def test_empty_selection_and_absent_labels(convert):
    [bare] = convert(records(row()), tags=[])
    assert bare.tags == {}
    assert bare.to_line_protocol() == 'cpu usage=0.5 1704067200000000000'
    [missing] = convert(records(row()), tags=['host', 'nope'])
    assert missing.tags == {'host': 'a'}


@bridge
def test_selection_matches_restricting_the_unrestricted_conversion(convert):
    source = records(row(), row(field='idle', value=3, host='b'), row(host=None))
    for selection in (['host'], ['core', 'region'], ['region', 'host', 'core']):
        unrestricted = convert(source)
        restricted = convert(source, tags=selection)
        for full, narrow in zip(unrestricted, restricted):
            expected = {key: full.tags[key] for key in selection if key in full.tags}
            assert narrow.tags == expected
            assert narrow.fields == full.fields
            assert narrow.to_dict()['time'] == full.to_dict()['time']
            assert narrow.measurement == full.measurement


@bridge
def test_none_valued_tag_is_handled_like_the_unrestricted_conversion(convert):
    source = records(row(host=None))
    [full] = convert(source)
    assert full.to_line_protocol() == 'cpu,region=eu,core=0 usage=0.5 1704067200000000000'
    [narrow] = convert(source, tags=['host', 'region'])
    assert narrow.to_line_protocol() == 'cpu,region=eu usage=0.5 1704067200000000000'


BAD_TAGS = [
    'host', ('host', 'host'), ['host', 'host'], ['_value'], ['_time'], ['_measurement'], ['result'],
    ['table'], [''], [None], [5], [b'host'], ['host', ''], {'host'}, {'host': 1}, 5,
    ['host', '_field'],
]


@bridge
@pytest.mark.parametrize('bad', BAD_TAGS, ids=lambda b: repr(b)[:24])
def test_invalid_selection_raises_value_error(convert, bad):
    with pytest.raises(ValueError):
        convert(records(row()), tags=bad)


def test_invalid_selection_is_rejected_even_without_records():
    with pytest.raises(ValueError):
        TableList().to_points(tags='host')
    with pytest.raises(ValueError):
        TableList([table([])]).to_points(tags=['result'])
    with pytest.raises(ValueError):
        Point.from_flux_records([], tags=['_x'])
    assert TableList().to_points(tags=['host']) == []


@bridge
def test_invalid_records_still_fail_under_a_valid_selection(convert):
    with pytest.raises(ValueError):
        convert(records(row(_measurement='')), tags=['host'])
    with pytest.raises(ValueError):
        convert(records(row(_field=None)), tags=['host'])


def test_from_flux_records_judges_the_series_by_selected_tags_only():
    usage = row(host='a', region='eu')
    idle = row(field='idle', value=3, host='a', region='us')
    source = records(usage, idle)
    with pytest.raises(ValueError):
        Point.from_flux_records(source)
    merged = Point.from_flux_records(source, tags=['host'])
    assert merged.tags == {'host': 'a'}
    assert merged.fields == {'usage': 0.5, 'idle': 3}
    assert merged.to_line_protocol() == 'cpu,host=a usage=0.5,idle=3i 1704067200000000000'
    merged_empty = Point.from_flux_records(source, tags=[])
    assert merged_empty.tags == {} and merged_empty.fields == {'usage': 0.5, 'idle': 3}
    with pytest.raises(ValueError):
        Point.from_flux_records(source, tags=['region'])
    with pytest.raises(ValueError):
        Point.from_flux_records(source, tags=['host', 'region'])


def test_from_flux_records_keeps_published_errors_under_selection():
    same = records(row(), row(value=9, host='a', region='us'))
    with pytest.raises(ValueError):
        Point.from_flux_records(same, tags=['host'])  # conflicting usage values
    with pytest.raises(ValueError):
        Point.from_flux_records([], tags=['host'])
    other_time = records(row(), row(field='idle', value=1, _time=datetime(2025, 1, 1, tzinfo=timezone.utc)))
    with pytest.raises(ValueError):
        Point.from_flux_records(other_time, tags=['host'])


def test_to_points_flattens_tables_in_order_and_leaves_sources_alone():
    first = table([row(host='a', region='x'), row(host='b', region='y')], table_id=0)
    second = table([row(host='c', region='z')], table_id=1)
    tables = TableList([first, TableList().concat_tables(), second])
    before = [dict(r.values) for t in tables for r in t.records]
    selection = ['region', 'host']
    points = tables.to_points(tags=selection)
    assert [p.tags for p in points] == [{'region': 'x', 'host': 'a'}, {'region': 'y', 'host': 'b'},
                                        {'region': 'z', 'host': 'c'}]
    assert selection == ['region', 'host']
    assert [dict(r.values) for t in tables for r in t.records] == before
    points[0].tag('extra', 1).field('usage', 99)
    assert [dict(r.values) for t in tables for r in t.records] == before
    assert tables.to_points(tags=['host'])[0].tags == {'host': 'a'}


def test_selected_points_feed_the_writer_like_unrestricted_points():
    tables = TableList([table([row(host='a'), row(field='idle', value=3, host='b')])])
    transport = Transport()
    writer = WriteApi(transport)
    writer.write_points(tables.to_points(tags=['host']))
    assert b''.join(transport.sent) == (b'cpu,host=a usage=0.5 1704067200000000000\n'
                                        b'cpu,host=b idle=3i 1704067200000000000\n')
    transport = Transport()
    WriteApi(transport).write_points(tables.to_points())
    assert b''.join(transport.sent) == (b'cpu,host=a,region=eu,core=0 usage=0.5 1704067200000000000\n'
                                        b'cpu,host=b,region=eu,core=0 idle=3i 1704067200000000000\n')
