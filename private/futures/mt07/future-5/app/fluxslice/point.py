"""Editable points and deterministic line-protocol serialization."""
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
import math
import re

_RFC3339 = re.compile('([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:[.]([0-9]{1,6}))?(?:(Z)|([+-])([0-9]{2}):([0-9]{2}))')

def _name(value, dimension):
    if value is None or not isinstance(value, str) or value == '':
        raise ValueError(dimension + ' must be a nonempty string')
    return value

def _escape(value, equals=False):
    text = str(value).replace('\\', '\\\\').replace(' ', '\\ ').replace(',', '\\,')
    return text.replace('=', '\\=') if equals else text

def _field_value(value, field_type):
    if value is None:
        return None
    if field_type is not None:
        if field_type not in ('int', 'uint', 'float'):
            raise ValueError('unsupported field type: ' + str(field_type))
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError('numeric field type requires a numeric value')
        if field_type == 'float':
            converted = float(value)
            return repr(converted) if math.isfinite(converted) else None
        converted = int(value)
        if field_type == 'uint' and converted < 0:
            raise ValueError('unsigned field cannot be negative')
        return str(converted) + ('u' if field_type == 'uint' else 'i')
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, int):
        return str(value) + 'i'
    if isinstance(value, float):
        return repr(value) if math.isfinite(value) else None
    if isinstance(value, str):
        return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'
    raise TypeError('unsupported field value: ' + type(value).__name__)

def _parse_rfc3339(text):
    match = _RFC3339.fullmatch(text)
    if match is None:
        raise ValueError('timestamp string must be RFC3339 with a timezone')
    (year, month, day, hour, minute, second, fraction, zulu, sign, off_hour, off_minute) = match.groups()
    if zulu:
        zone = timezone.utc
    else:
        offset = timedelta(hours=int(off_hour), minutes=int(off_minute))
        zone = timezone(-offset if sign == '-' else offset)
    return datetime(int(year), int(month), int(day), int(hour), int(minute), int(second), int((fraction or '').ljust(6, '0')), tzinfo=zone)

def _timestamp(value, precision):
    scales = {'ns': 1000000000, 'us': 1000000, 'ms': 1000, 's': 1}
    if precision not in scales:
        raise ValueError('unsupported timestamp precision: ' + str(precision))
    if value is None:
        return None
    if isinstance(value, int) and (not isinstance(value, bool)):
        return value
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError('timestamp must be an integer or timezone-aware datetime')
    delta = value.astimezone(timezone.utc) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    microseconds = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
    if precision == 'ns':
        return microseconds * 1000
    if precision == 'us':
        return microseconds
    divisor = 1000 if precision == 'ms' else 1000000
    return microseconds // divisor

class Point:

    def __init__(self, measurement):
        _name(measurement, 'measurement')
        self.measurement = measurement
        self.tags = {}
        self.fields = {}
        self._time = None
        self._precision = 'ns'
        self.field_types = {}

    def tag(self, key, value):
        _name(key, 'tag key')
        self.tags[key] = value
        return self

    def field(self, key, value):
        _name(key, 'field key')
        self.fields[key] = value
        return self

    @classmethod
    def from_flux_record(cls, record):
        values = record.values
        measurement = values.get('_measurement')
        field = values.get('_field')
        if not isinstance(measurement, str) or not measurement or (not isinstance(field, str)) or (not field):
            raise ValueError('record must have a measurement and field')
        if '_value' not in values:
            raise ValueError('record must have _value')
        point = cls(measurement)
        point.field(field, values['_value'])
        for (key, value) in values.items():
            if key not in ('result', 'table') and (not key.startswith('_')):
                point.tag(key, value)
        point.time(values.get('_time'))
        return point

    def to_line_protocol(self):
        fields = []
        for (key, value) in self.fields.items():
            encoded = _field_value(value, self.field_types.get(key))
            if encoded is not None:
                fields.append(_escape(key, True) + '=' + encoded)
        if not fields:
            return ''
        dimensions = [_escape(self.measurement)]
        for (key, value) in self.tags.items():
            if value is not None and value != '':
                dimensions.append(_escape(key, True) + '=' + _escape(value, True))
        line = ','.join(dimensions) + ' ' + ','.join(fields)
        timestamp = _timestamp(self._time, self._precision)
        if timestamp is not None:
            line += ' ' + str(timestamp)
        return line

    def time(self, value, precision='ns'):
        if isinstance(value, str):
            value = _parse_rfc3339(value)
        _timestamp(value, precision)
        self._time = value
        self._precision = precision
        return self

    def copy(self):
        point = Point(self.measurement)
        point.tags = dict(self.tags)
        point.fields = dict(self.fields)
        point.field_types = dict(self.field_types)
        point._time = self._time
        point._precision = self._precision
        return point

    def __eq__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        return self.measurement == other.measurement and self.tags == other.tags and (self.fields == other.fields) and (self.field_types == other.field_types) and (self._time == other._time) and (self._precision == other._precision)

    def to_dict(self):
        return {'measurement': self.measurement, 'tags': dict(self.tags), 'fields': dict(self.fields), 'time': self._time, 'field_types': dict(self.field_types)}

    @classmethod
    def from_dict(cls, data, precision='ns'):
        if not isinstance(data, Mapping) or set(data) != {'measurement', 'tags', 'fields', 'time', 'field_types'}:
            raise ValueError('malformed point dictionary')
        if any((not isinstance(data[key], Mapping) for key in ('tags', 'fields', 'field_types'))):
            raise ValueError('point tags, fields, and field_types must be mappings')
        point = cls(data['measurement'])
        for (key, value) in data['tags'].items():
            point.tag(key, value)
        for (key, value) in data['fields'].items():
            point.field(key, value)
        for (key, value) in data['field_types'].items():
            _name(key, 'field type key')
            if key not in point.fields or value not in ('int', 'uint', 'float'):
                raise ValueError('invalid field type override')
            point.field_types[key] = value
        point.time(data['time'], precision)
        return point

    @classmethod
    def from_flux_records(cls, records):
        merged = None
        for record in records:
            point = cls.from_flux_record(record)
            if merged is None:
                merged = point
                continue
            if point.measurement != merged.measurement or point._time != merged._time or point.tags != merged.tags:
                raise ValueError('records do not belong to one measurement/time/tag series')
            for (key, value) in point.fields.items():
                if key in merged.fields and merged.fields[key] != value:
                    raise ValueError('conflicting field values: ' + key)
                merged.fields[key] = value
        if merged is None:
            raise ValueError('cannot merge empty records')
        return merged
