"""Future 4: null marker honored by both TableList.to_csv and TableList.from_csv."""

import csv
from io import StringIO

import pytest

from fluxslice import FluxTable, Point, TableList, parse_flux_csv


def parse(text, delimiter=','):
    return list(csv.reader(StringIO(text, newline=''), delimiter=delimiter))


def schema(*labels):
    # Schemas come from the published annotated-CSV parser, not an unpublished column constructor.
    width = len(labels)
    text = ('#datatype,' + ','.join(['string'] * width) + '\n#group,' + ','.join(['false'] * width) +
            '\n#default,' + ','.join([''] * width) + '\n' + ','.join(labels) + '\n')
    return parse_flux_csv(text)[0].columns


def tables():
    first = FluxTable.from_records([{'a': 'p', 'b': None, 'c': 'x'}, {'a': None, 'b': 'y', 'c': None}])
    second = FluxTable.from_records([{'a': 'q', 'd': 'z'}])
    return TableList([first, second])


def snapshot(tl):
    return [([c.label for c in t.columns], [dict(r.values) for r in t.records]) for t in tl]


DELIMITERS = [',', ';', '\t']
MARKERS = ['NULL', r'\N', 'N/A', 'a b', '']


@pytest.mark.parametrize('delimiter', DELIMITERS)
@pytest.mark.parametrize('marker', MARKERS)
def test_to_csv_writes_the_marker_for_none_and_missing_cells(marker, delimiter):
    source = tables()
    before = snapshot(source)
    rows = parse(source.to_csv(delimiter=delimiter, null=marker), delimiter)
    assert rows == [['a', 'b', 'c', 'd'],
                    ['p', marker, 'x', marker],
                    [marker, 'y', marker, marker],
                    ['q', marker, marker, 'z']]
    assert snapshot(source) == before


@pytest.mark.parametrize('marker', ['NULL', ''])
def test_to_csv_explicit_columns_use_the_marker_for_undeclared_labels(marker):
    rows = parse(tables().to_csv(columns=['d', 'zzz', 'a'], null=marker))
    assert rows == [['d', 'zzz', 'a'], [marker, marker, 'p'], [marker, marker, marker],
                    ['z', marker, 'q']]


def test_default_marker_is_canonical41_behavior():
    default = tables().to_csv()
    assert default == tables().to_csv(null='')
    assert parse(default) == [['a', 'b', 'c', 'd'], ['p', '', 'x', ''], ['', 'y', '', ''], ['q', '', '', 'z']]


def test_marker_does_not_change_other_cells_or_quoting():
    table = FluxTable.from_records([
        {'a': 'x,y', 'b': 'line\nbreak', 'c': None, 'd': '"q"', 'e': ''}])
    rows = parse(TableList([table]).to_csv(null='NULL'))
    assert rows == [['a', 'b', 'c', 'd', 'e'],
                    ['x,y', 'line\nbreak', 'NULL', '"q"', '']]


def test_marker_may_contain_the_delimiter_and_still_round_trips():
    marker = 'n,a'
    text = tables().to_csv(null=marker)
    assert parse(text)[1] == ['p', marker, 'x', marker]
    back = TableList.from_csv(text, null=marker)
    assert back[0].records[0].values == {'a': 'p', 'b': None, 'c': 'x', 'd': None}


def test_empty_results_stay_empty_with_a_marker():
    assert TableList().to_csv(null='NULL') == ''
    assert TableList([TableList().concat_tables()]).to_csv(null='NULL') == ''
    assert parse(TableList([FluxTable.from_records([], columns=schema('a', 'b'))]).to_csv(null='NULL')) == [['a', 'b']]


def test_to_csv_rejects_values_that_collide_with_a_nonempty_marker():
    source = TableList([FluxTable.from_records([{'a': 'x', 'b': 'NULL'}])])
    with pytest.raises(ValueError):
        source.to_csv(null='NULL')
    assert [dict(r.values) for r in source[0].records] == [{'a': 'x', 'b': 'NULL'}]
    assert parse(source.to_csv(null='N/A')) == [['a', 'b'], ['x', 'NULL']]
    source = TableList([FluxTable.from_records([{'a': 'x', 'b': ''}, {'a': None, 'b': None}])])
    assert parse(source.to_csv(null='NULL')) == [['a', 'b'], ['x', ''], ['NULL', 'NULL']]
    assert parse(source.to_csv()) == [['a', 'b'], ['x', ''], ['', '']]


@pytest.mark.parametrize('delimiter', DELIMITERS)
@pytest.mark.parametrize('marker', ['NULL', r'\N', ''])
def test_from_csv_turns_marker_cells_into_none(marker, delimiter):
    cells = [['1', marker, 'x'], [marker, 'NULL', '']]
    text = delimiter.join(['a', 'b', 'c']) + '\n' + ''.join(delimiter.join(c) + '\n' for c in cells)
    result = TableList.from_csv(text, delimiter=delimiter, null=marker)
    assert len(result) == 1
    table = result[0]
    assert [c.label for c in table.columns] == ['a', 'b', 'c']
    expected = [{label: (None if cell == marker else cell) for label, cell in zip('abc', row)} for row in cells]
    assert [dict(r.values) for r in table.records] == expected
    assert [r.row for r in table.records] == [[row[label] for label in 'abc'] for row in expected]


def test_from_csv_default_keeps_strings_and_never_converts_the_header():
    text = 'NULL,b\nNULL,\nx,y\n'
    default = TableList.from_csv(text)
    assert [dict(r.values) for r in default[0].records] == [{'NULL': 'NULL', 'b': ''}, {'NULL': 'x', 'b': 'y'}]
    marked = TableList.from_csv(text, null='NULL')
    assert [c.label for c in marked[0].columns] == ['NULL', 'b']
    assert [dict(r.values) for r in marked[0].records] == [{'NULL': None, 'b': ''}, {'NULL': 'x', 'b': 'y'}]
    assert [list(r.values) for r in marked[0].records] == [['NULL', 'b'], ['NULL', 'b']]


def test_from_csv_marker_is_an_exact_whole_cell_match():
    text = 'a,b\nNULL ,xNULL\nnull,NULLS\n'
    result = TableList.from_csv(text, null='NULL')
    assert [dict(r.values) for r in result[0].records] == [{'a': 'NULL ', 'b': 'xNULL'},
                                                           {'a': 'null', 'b': 'NULLS'}]


@pytest.mark.parametrize('delimiter', DELIMITERS)
@pytest.mark.parametrize('marker', ['NULL', '', 'N/A'])
def test_round_trip_preserves_nulls_and_text(marker, delimiter):
    source = TableList([FluxTable.from_records([
        {'a': 'p', 'b': None, 'c': 'x,y'},
        {'a': None, 'b': 'line\nbreak', 'c': None},
        {'a': 'r', 'b': 'y', 'c': '"q"'}], columns=schema('a', 'b', 'c', 'zzz'))])
    text = source.to_csv(delimiter=delimiter, null=marker)
    back = TableList.from_csv(text, delimiter=delimiter, null=marker)
    assert [c.label for c in back[0].columns] == ['a', 'b', 'c', 'zzz']
    assert [dict(r.values) for r in back[0].records] == [
        {'a': 'p', 'b': None, 'c': 'x,y', 'zzz': None},
        {'a': None, 'b': 'line\nbreak', 'c': None, 'zzz': None},
        {'a': 'r', 'b': 'y', 'c': '"q"', 'zzz': None}]
    # exporting the imported table again reproduces the same text
    assert back.to_csv(delimiter=delimiter, null=marker) == text


def test_imported_nulls_flow_into_points_like_any_missing_value():
    text = '_measurement,_field,_value,host\ncpu,usage,0.5,NULL\ncpu,idle,3,a\n'
    points = TableList.from_csv(text, null='NULL').to_points()
    assert [p.to_line_protocol() for p in points] == ['cpu usage="0.5"', 'cpu,host=a idle="3"']
    assert isinstance(points[0], Point)


@pytest.mark.parametrize('bad', [None, 0, 5, b'NULL', ['NULL'], ('NULL',), object()])
def test_to_csv_requires_a_string_marker(bad):
    with pytest.raises(ValueError):
        tables().to_csv(null=bad)
    with pytest.raises(ValueError):
        TableList().to_csv(null=bad)


@pytest.mark.parametrize('bad', [0, 5, b'NULL', ['NULL'], ('NULL',), object()])
def test_from_csv_requires_none_or_a_string_marker(bad):
    with pytest.raises(ValueError):
        TableList.from_csv('a,b\n1,2\n', null=bad)
    with pytest.raises(ValueError):
        TableList.from_csv('', null=bad)


def test_published_csv_errors_and_edges_still_apply_with_a_marker():
    assert TableList.from_csv('', null='NULL') == TableList()
    header_only = TableList.from_csv('a,b\n', null='NULL')
    assert len(header_only) == 1 and header_only[0].records == []
    assert [c.label for c in header_only[0].columns] == ['a', 'b']
    with pytest.raises(ValueError):
        TableList.from_csv('a,a\n1,2\n', null='NULL')
    with pytest.raises(ValueError):
        TableList.from_csv('a,b\n1\n', null='NULL')
    skipped = TableList.from_csv('a,b\n\n1,NULL\n\n', null='NULL')
    assert [dict(r.values) for r in skipped[0].records] == [{'a': '1', 'b': None}]
    quoted = TableList.from_csv('a,b\n"x,y","NULL"\n', null='NULL')
    assert [dict(r.values) for r in quoted[0].records] == [{'a': 'x,y', 'b': None}]
