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

    def select(self, columns):
        schema = _copy_columns(self.columns)
        by_label = {c.label: c for c in schema}
        labels = list(columns)
        _unique(labels)
        declared = [label for label in labels if label in by_label]
        records = (record.select(declared) for record in self.records)
        return _table_copy(self, records, [by_label.get(label, label) for label in labels])

    def filter_records(self, predicate):
        kept = []
        for record in self.records:
            candidate = FluxRecord(record.table, record.values)
            if predicate(candidate):
                kept.append(record)
        return _table_copy(self, kept)

    def group_by(self, columns):
        schema = _copy_columns(self.columns)
        labels = list(columns)
        _unique(labels)
        declared = {c.label for c in schema}
        if any((label not in declared for label in labels)):
            raise ValueError('unknown column')
        groups = {}
        for record in self.records:
            key = tuple((record.values.get(label) for label in labels))
            try:
                hash(key)
            except TypeError as exc:
                raise ValueError('unhashable grouping key') from exc
            groups.setdefault(key, []).append(record)
        for col in schema:
            col.group = col.label in labels
        return TableList((_table_copy(self, records, schema) for records in groups.values()))

    def aggregate(self, column, operation):
        _require_column(self, column)
        if operation not in ('count', 'sum', 'min', 'max', 'mean'):
            raise ValueError('unknown aggregate operation: ' + str(operation))
        values = [r.values.get(column) for r in self.records if r.values.get(column) is not None]
        if operation == 'count':
            return len(values)
        if operation == 'sum':
            return sum(values)
        if not values:
            return None
        if operation == 'mean':
            return sum(values) / len(values)
        if operation == 'min':
            return min(values)
        return max(values)

    def map_records(self, function):
        _copy_columns(self.columns)
        labels = {c.label for c in self.columns}
        mapped = []
        for record in self.records:
            candidate = FluxRecord(record.table, record.values)
            result = function(candidate)
            if isinstance(result, FluxRecord):
                result = result.values
            if not isinstance(result, Mapping):
                raise TypeError('record transform must return a mapping')
            if any((key not in labels for key in result)):
                raise ValueError('transform returned an undeclared column')
            mapped.append(FluxRecord(record.table, result))
        return _table_copy(self, mapped)

    def difference(self, column, non_negative=False):
        _require_column(self, column)
        result = []
        for (previous, current) in zip(self.records, self.records[1:]):
            before = previous.values.get(column)
            after = current.values.get(column)
            delta = None if before is None or after is None else after - before
            if non_negative and delta is not None and (delta < 0):
                delta = None
            values = dict(current.values)
            values[column] = delta
            result.append(FluxRecord(current.table, values))
        return _table_copy(self, result)

    def fill(self, column, value=None, use_previous=False):
        _require_column(self, column)
        if use_previous and value is not None:
            raise ValueError('constant value and use_previous are mutually exclusive')
        result = []
        previous = None
        for record in self.records:
            values = dict(record.values)
            current = values.get(column)
            if current is None:
                values[column] = previous if use_previous else value
            else:
                previous = current
            result.append(FluxRecord(record.table, values))
        return _table_copy(self, result)

class TableList(list):

    def concat_tables(self):
        columns = []
        seen = set()
        records = []
        for table in self:
            for col in _copy_columns(table.columns):
                if col.label not in seen:
                    seen.add(col.label)
                    col.group = False
                    columns.append(col)
            records.extend(table.records)
        return _table_copy(FluxTable(), records, columns)

    def to_points(self):
        from .point import Point
        return [Point.from_flux_record(record) for table in self for record in table.records]

    def to_csv(self, columns=None, delimiter=',', null=''):
        if not isinstance(null, str):
            raise ValueError('null must be a string')
        if columns is None:
            labels = list(dict.fromkeys((c.label for table in self for c in table.columns)))
            if not labels:
                return ''
        else:
            labels = list(columns)
        output = StringIO(newline='')
        writer = csv.writer(output, delimiter=delimiter, lineterminator='\n')
        writer.writerow(labels)
        for table in self:
            for record in table.records:
                row = []
                for label in labels:
                    value = record.values.get(label)
                    if value is None:
                        row.append(null)
                        continue
                    text = value.isoformat() if isinstance(value, datetime) else str(value)
                    if null != '' and text == null:
                        raise ValueError('value collides with the null marker')
                    row.append(text)
                writer.writerow(row)
        return output.getvalue()

    @classmethod
    def from_csv(cls, text, delimiter=',', null=None):
        if null is not None and (not isinstance(null, str)):
            raise ValueError('null must be None or a string')
        reader = csv.reader(StringIO(text, newline=''), delimiter=delimiter, strict=True)
        header = None
        rows = []
        try:
            for row in reader:
                if row == []:
                    continue
                if header is None:
                    header = row
                    _unique(header)
                    continue
                if len(row) != len(header):
                    raise ValueError('CSV row width does not match header')
                rows.append(dict(zip(header, [None if null is not None and cell == null else cell for cell in row])))
        except csv.Error as exc:
            raise ValueError('malformed CSV: ' + str(exc)) from exc
        if header is None:
            return cls()
        return cls([FluxTable.from_records(rows, columns=header)])

    def iter_records(self):
        for table in self:
            yield from table.records

    def find_record(self, predicate, default=None):
        for record in self.iter_records():
            if predicate(record):
                return record
        return default

    def distinct_values(self, column):
        values = []
        for record in self.iter_records():
            value = record.values.get(column)
            if not any((value == prior for prior in values)):
                values.append(value)
        return values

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

def _table_copy(source, records, columns=None):
    schema = _copy_columns(source.columns if columns is None else columns)
    labels = [c.label for c in schema]
    copied = [FluxRecord(record.table, {key: record.values.get(key) for key in labels}) for record in records]
    return FluxTable(schema, copied, source.table_id)

def _require_column(table, column):
    _copy_columns(table.columns)
    if column not in [c.label for c in table.columns]:
        raise ValueError('unknown column: ' + str(column))
