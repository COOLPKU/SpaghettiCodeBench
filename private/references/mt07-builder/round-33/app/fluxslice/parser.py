"""Flux annotated CSV classification and native cell conversion."""
import csv
from datetime import datetime
from io import StringIO
from .tables import FluxColumn, FluxRecord, FluxTable, TableList

class FluxCsvParserException(ValueError):
    pass

class FluxQueryException(Exception):

    def __init__(self, message, reference=None):
        super().__init__(message)
        self.reference = reference

def _validate_datatype(datatype):
    if datatype not in ('string', 'long', 'double', 'boolean', 'dateTime:RFC3339', 'dateTime:RFC3339Nano'):
        raise FluxCsvParserException('unsupported datatype: ' + datatype)

def _convert_cell(value, datatype):
    _validate_datatype(datatype)
    if value == '':
        return None
    try:
        if datatype == 'string':
            return value
        if datatype == 'long':
            return int(value)
        if datatype == 'double':
            return float(value)
        if datatype == 'boolean':
            folded = value.lower()
            if folded not in ('true', 'false'):
                raise ValueError('boolean must be true or false')
            return folded == 'true'
        timestamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if timestamp.utcoffset() is None:
            raise ValueError('timestamp must have a timezone')
        return timestamp
    except ValueError as exc:
        raise FluxCsvParserException('invalid ' + datatype + ' cell: ' + value) from exc

def parse_flux_csv(text):
    tables = TableList()
    metadata = {}
    labels = None
    current = None
    boundary = None
    leading_empty = False
    error_header = False
    error_received = False
    reader = csv.reader(StringIO(text, newline=''), strict=True)
    try:
        for raw in reader:
            if not raw:
                continue
            first = raw[0]
            if first.startswith('#') and first not in ('#datatype', '#group', '#default'):
                continue
            if first in ('#datatype', '#group', '#default'):
                if first == '#datatype':
                    metadata = {}
                    labels = None
                    current = None
                    boundary = None
                    error_header = False
                metadata[first[1:]] = raw[1:]
                continue
            if labels is None:
                leading_empty = raw[0] == ''
                labels = raw[1:] if leading_empty else raw
                if labels and labels[0] == 'error':
                    if labels != ['error', 'reference']:
                        raise FluxCsvParserException('malformed error header')
                    error_header = True
                    continue
                if len(set(labels)) != len(labels):
                    raise ValueError('duplicate column label')
                for annotation in ('datatype', 'group', 'default'):
                    if annotation not in metadata or len(metadata[annotation]) != len(labels):
                        raise ValueError('annotation width does not match header: ' + annotation)
                for datatype in metadata['datatype']:
                    _validate_datatype(datatype)
                columns = []
                for (i, label) in enumerate(labels):
                    columns.append(FluxColumn(i, label, metadata['datatype'][i], metadata['group'][i].lower() == 'true', metadata['default'][i]))
                default_id = 0
                if 'table' in labels:
                    default = metadata['default'][labels.index('table')]
                    if default != '':
                        default_id = int(default)
                current = FluxTable(columns, table_id=default_id)
                tables.append(current)
                continue
            row = raw
            if leading_empty:
                if raw[0] != '':
                    raise ValueError('missing leading annotation column')
                row = raw[1:]
            if error_header:
                if len(row) != 2 or not row[0]:
                    raise FluxCsvParserException('malformed error payload')
                error_received = True
                raise FluxQueryException(row[0], row[1])
            if row and row[0] == 'error' and (len(row) == 3):
                if not row[1]:
                    raise FluxCsvParserException('malformed error payload')
                raise FluxQueryException(row[1], row[2])
            if len(row) != len(labels):
                raise ValueError('CSV row width does not match header')
            values = {}
            for (i, (label, cell)) in enumerate(zip(labels, row)):
                value = cell
                if cell == '' and metadata['default'][i] != '':
                    values[label] = metadata['default'][i]
                    continue
                value = _convert_cell(value, metadata['datatype'][i])
                values[label] = value
            table_id = values.get('table')
            if table_id is None or table_id == '':
                table_id = current.table_id
            elif isinstance(table_id, str):
                table_id = int(table_id)
            key = (values.get('result'), table_id)
            if boundary is not None and key != boundary:
                columns = [FluxColumn(c.index, c.label, c.datatype, metadata['group'][c.index].lower() == 'true', metadata['default'][c.index]) for c in current.columns]
                current = FluxTable(columns, table_id=table_id)
                tables.append(current)
            current.table_id = table_id
            boundary = key
            current.records.append(FluxRecord(table_id, values))
    except csv.Error as exc:
        raise ValueError('malformed CSV: ' + str(exc)) from exc
    if error_header and (not error_received):
        raise FluxCsvParserException('missing error payload')
    if metadata and labels is None:
        raise ValueError('missing annotated CSV header')
    return tables
