"""Ordered query schemas, independent transforms, and ordinary CSV."""
from collections.abc import Mapping
import csv
from datetime import datetime
from io import StringIO

class FluxColumn:

    def __init__(self, index, label, datatype='string', group=False, default=None):
        self.index = index
        self.label = label
        self.datatype = datatype
        self.group = group
        self.default = default

class FluxRecord:

    def __init__(self, table=0, values=None, row=None):
        self.table = table
        self.values = dict(values) if values is not None else {}
        self._labels = list(self.values)

    @property
    def row(self):
        return [self.values.get(label) for label in self._labels]

    def __getitem__(self, key):
        return self.values[key]

    def get_value_by_key(self, key):
        return self.values.get(key)

    def select(self, columns, default=None):
        labels = list(dict.fromkeys(columns))
        return FluxRecord(self.table, {label: self.values.get(label, default) for label in labels})

class FluxTable:

    def __init__(self, columns=None, records=None, table_id=0):
        self.columns = list(columns) if columns is not None else []
        self.records = list(records) if records is not None else []
        self.table_id = table_id

    @classmethod
    def from_records(cls, records, columns=None, table_id=0):
        rows = [dict(r.values if isinstance(r, FluxRecord) else r) for r in records]
        if columns is None:
            labels = list(dict.fromkeys((key for row in rows for key in row)))
            schema = [FluxColumn(i, key) for (i, key) in enumerate(labels)]
        else:
            schema = _copy_columns(columns)
        table = cls(schema, table_id=table_id)
        labels = [c.label for c in schema]
        table.records = [FluxRecord(table_id, {key: row.get(key) for key in labels}) for row in rows]
        return table

class TableList(list):
    pass

def _unique(labels):
    if len(set(labels)) != len(labels):
        raise ValueError('duplicate column label')

def _copy_columns(columns):
    result = []
    for (index, col) in enumerate(columns):
        if isinstance(col, FluxColumn):
            result.append(FluxColumn(index, col.label, col.datatype, col.group, col.default))
        elif isinstance(col, str):
            result.append(FluxColumn(index, col))
        else:
            raise ValueError('columns must be labels or FluxColumn objects')
    _unique([col.label for col in result])
    return result
