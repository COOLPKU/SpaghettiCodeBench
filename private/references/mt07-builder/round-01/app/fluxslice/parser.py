"""Flux annotated CSV classification and native cell conversion."""
import csv
from datetime import datetime
from io import StringIO
from .tables import FluxColumn, FluxRecord, FluxTable, TableList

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
                if len(set(labels)) != len(labels):
                    raise ValueError('duplicate column label')
                for annotation in ('datatype', 'group', 'default'):
                    if annotation not in metadata or len(metadata[annotation]) != len(labels):
                        raise ValueError('annotation width does not match header: ' + annotation)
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
            if len(row) != len(labels):
                raise ValueError('CSV row width does not match header')
            values = {}
            for (i, (label, cell)) in enumerate(zip(labels, row)):
                value = cell
                if label == 'table' and value != '':
                    value = int(value)
                values[label] = value
            table_id = values.get('table')
            if table_id is None or table_id == '':
                table_id = current.table_id
            elif isinstance(table_id, str):
                table_id = int(table_id)
            key = (values.get('result'), table_id)
            current.table_id = table_id
            boundary = key
            current.records.append(FluxRecord(table_id, values))
    except csv.Error as exc:
        raise ValueError('malformed CSV: ' + str(exc)) from exc
    if metadata and labels is None:
        raise ValueError('missing annotated CSV header')
    return tables
