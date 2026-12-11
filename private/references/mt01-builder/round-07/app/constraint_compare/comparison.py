"""Deterministic comparison of reflected and metadata check constraints.

The comparison reads both iterables without mutating them and returns plain
result dictionaries that keep the originating provenance of every change.
"""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class ConstraintRecord:
    """One check-constraint record carrying its source provenance."""
    name: str
    sql: str
    table: str
    schema: str | None = None
    origin: str = 'metadata'

@dataclass(frozen=True)
class ComparisonContext:
    """Per-pair context handed to callback policies."""
    schema: str | None
    table: str
    dialect: str

def compare(reflected, metadata, compare_checks=True, dialect='generic'):
    callback = compare_checks if callable(compare_checks) else None
    reflected_records = list(reflected)
    metadata_records = list(metadata)
    reflected_index = {}
    metadata_index = {}
    for record in reflected_records:
        reflected_index[record.schema, record.table, record.name] = record
    for record in metadata_records:
        metadata_index[record.schema, record.table, record.name] = record
    results = []
    run_matched = True
    if run_matched:
        for (key, old) in reflected_index.items():
            new = metadata_index.get(key)
            if new is None:
                continue
            if callback is not None:
                callback(ComparisonContext(old.schema, old.table, dialect), old, new)
            differs = old.sql != new.sql
            if differs:
                results.append(_result('drop', old))
                results.append(_result('add', new))
    for (key, old) in reflected_index.items():
        if key not in metadata_index:
            results.append(_result('drop', old))
    for (key, new) in metadata_index.items():
        if key not in reflected_index:
            results.append(_result('add', new))
    results.sort(key=_sort_key)
    return results

def _sort_key(result):
    action_order = 0 if result['action'] == 'drop' else 1
    return (result['schema'] or '', result['table'], result['name'], action_order)

def _result(action, record):
    return {'action': action, 'schema': record.schema, 'table': record.table, 'name': record.name, 'sql': record.sql}
