"""Future 2: atomic, fluent Point.update over canonical41 editable points."""

from datetime import datetime, timezone

import pytest

from fluxslice import FluxTable, Point, WriteApi


class Transport:
    def __init__(self):
        self.sent = []

    def send(self, payload):
        self.sent.append(payload)


def test_update_returns_the_same_point():
    point = Point('m').tag('host', 'a').field('v', 1)
    assert point.update(fields={'v': 2}, tags={'host': 'b'}) is point
    assert point.fields == {'v': 2}
    assert point.tags == {'host': 'b'}


def test_update_replaces_existing_and_adds_new_keys():
    point = Point('m').tag('host', 'a').field('v', 1).field('keep', 5)
    point.update(fields={'v': 2, 'w': 3}, tags={'region': 'eu'})
    assert point.fields == {'v': 2, 'keep': 5, 'w': 3}
    assert point.tags == {'host': 'a', 'region': 'eu'}


def test_update_accepts_one_side_at_a_time():
    point = Point('m').tag('host', 'a').field('v', 1)
    point.update(fields={'v': 2})
    assert point.fields == {'v': 2} and point.tags == {'host': 'a'}
    point.update(tags={'host': 'z'})
    assert point.fields == {'v': 2} and point.tags == {'host': 'z'}


def test_update_keeps_falsey_values():
    point = Point('m').field('v', 1)
    point.update(fields={'zero': 0, 'false': False, 'empty': '', 'none': None, 'fzero': 0.0})
    assert point.fields == {'v': 1, 'zero': 0, 'false': False, 'empty': '', 'none': None, 'fzero': 0.0}


def test_invalid_tag_key_leaves_fields_untouched():
    point = Point('m').tag('host', 'a').field('v', 1)
    with pytest.raises(ValueError):
        point.update(fields={'v': 2, 'w': 3}, tags={'': 'x'})
    assert point.fields == {'v': 1}
    assert point.tags == {'host': 'a'}


def test_invalid_field_key_leaves_tags_untouched():
    point = Point('m').tag('host', 'a').field('v', 1)
    with pytest.raises(ValueError):
        point.update(fields={'v': 2, 5: 3}, tags={'host': 'b'})
    assert point.fields == {'v': 1}
    assert point.tags == {'host': 'a'}


@pytest.mark.parametrize('kwargs', [
    {'fields': [('v', 2)]},
    {'tags': [('host', 'b')]},
    {'fields': 'v=2'},
    {'tags': 3},
])
def test_non_mapping_arguments_are_rejected_without_changes(kwargs):
    point = Point('m').tag('host', 'a').field('v', 1)
    with pytest.raises(TypeError):
        point.update(**kwargs)
    assert point.fields == {'v': 1}
    assert point.tags == {'host': 'a'}


def test_empty_update_is_a_noop():
    point = Point('m').tag('host', 'a').field('v', 1)
    before = point.to_dict()
    assert point.update() is point
    assert point.update(fields=None, tags=None) is point
    assert point.update(fields={}, tags={}) is point
    assert point.to_dict() == before


def test_update_snapshots_input_mappings():
    point = Point('m').field('v', 1)
    fields = {'v': 2, 'w': 3}
    tags = {'host': 'a'}
    point.update(fields=fields, tags=tags)
    fields['v'] = 99
    tags['host'] = 'z'
    assert point.fields == {'v': 2, 'w': 3}
    assert point.tags == {'host': 'a'}


def test_update_preserves_timestamp_precision_and_serialization():
    point = Point('m').tag('host', 'a').field('v', 1)
    point.time(datetime(2024, 1, 1, tzinfo=timezone.utc), 'ms')
    point.update(fields={'v': 2, 'w': 3}, tags={'host': 'b'})
    assert point.to_line_protocol() == 'm,host=b v=2i,w=3i 1704067200000'


def test_update_does_not_alias_the_source_point():
    source = Point('m').tag('host', 'a').field('v', 1)
    clone = source.copy().update(fields={'v': 2}, tags={'host': 'b'})
    assert source.fields == {'v': 1} and source.tags == {'host': 'a'}
    assert clone.fields == {'v': 2} and clone.tags == {'host': 'b'}


def test_update_regression_keeps_canonical_point_and_writer_behavior():
    source = FluxTable.from_records([{'_measurement': 'cpu', '_field': 'usage', '_value': 0.5, 'core': '0'}])
    record = source.records[0]
    point = Point.from_flux_record(record)
    assert point.to_dict() == {
        'measurement': 'cpu',
        'tags': {'core': '0'},
        'fields': {'usage': 0.5},
        'time': None,
        'field_types': {},
    }
    restored = Point.from_dict(point.to_dict())
    assert restored.to_dict() == point.to_dict()
    assert restored.to_line_protocol() == point.to_line_protocol() == 'cpu,core=0 usage=0.5'
    transport = Transport()
    writer = WriteApi(transport)
    writer.write(point.update(fields={'usage': 2}))
    assert transport.sent == [b'cpu,core=0 usage=2i\n']
