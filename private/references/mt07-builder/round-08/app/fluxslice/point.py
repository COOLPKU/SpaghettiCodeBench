"""Editable points and deterministic line-protocol serialization."""
from collections.abc import Mapping
from datetime import datetime, timezone
import math

def _name(value, dimension):
    if value is None or not isinstance(value, str) or value == '':
        raise ValueError(dimension + ' must be a nonempty string')
    return value

class Point:

    def __init__(self, measurement):
        _name(measurement, 'measurement')
        self.measurement = measurement
        self.tags = {}
        self.fields = {}
        self._time = None
        self._precision = 'ns'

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
        point._time = values.get('_time')
        return point
