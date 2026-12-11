"""Deterministic comparison of reflected and metadata check constraints.

The comparison reads both iterables without mutating them and returns plain
result dictionaries that keep the originating provenance of every change.
"""
from __future__ import annotations
from dataclasses import dataclass
from .errors import ConstraintCompareError
from .sqlite_tokens import canonical_sql
_ORIGINS = ('reflected', 'metadata')
_DIRECTIONS = ('forward', 'reverse')
_CALLBACK_CONTRACT = 'callback return contract: return True to force a difference, False to force equality, or None to delegate to the configured SQL comparison'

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

def compare(reflected, metadata, compare_checks=True, name_normalizer=None, compare_sql=False, dialect='generic', direction='forward'):
    if not (compare_checks is True or compare_checks is False or callable(compare_checks)):
        raise ConstraintCompareError('compare_checks must be True, False, or a callable')
    if name_normalizer is not None and (not callable(name_normalizer)):
        raise ConstraintCompareError('name_normalizer must be None or a callable')
    if not isinstance(compare_sql, bool):
        raise ConstraintCompareError('compare_sql must be True or False')
    if not isinstance(direction, str) or direction not in _DIRECTIONS:
        raise ConstraintCompareError('direction must be forward or reverse')
    reverse = direction == 'reverse'
    use_sqlite_sql = compare_sql and dialect == 'sqlite'
    callback = compare_checks if callable(compare_checks) else None
    reflected_records = list(reflected)
    metadata_records = list(metadata)
    reflected_index = _index(reflected_records, 'reflected', name_normalizer)
    metadata_index = _index(metadata_records, 'metadata', name_normalizer)
    results = []
    run_matched = compare_checks is not False
    if run_matched:
        for (key, old) in reflected_index.items():
            new = metadata_index.get(key)
            if new is None:
                continue
            decision = None
            if callback is not None:
                decision = callback(ComparisonContext(old.schema, old.table, dialect), old, new)
            if decision is True:
                _replace(results, old, new, reverse)
                continue
            if decision is False:
                continue
            if decision is not None:
                raise ConstraintCompareError(_CALLBACK_CONTRACT)
            differs = not _sql_equivalent(old.sql, new.sql, use_sqlite_sql)
            if differs:
                _replace(results, old, new, reverse)
    for (key, old) in reflected_index.items():
        if key not in metadata_index:
            results.append(_result('add' if reverse else 'drop', old))
    for (key, new) in metadata_index.items():
        if key not in reflected_index:
            results.append(_result('drop' if reverse else 'add', new))
    results.sort(key=_sort_key)
    return results

def _replace(results, old, new, reverse):
    if reverse:
        results.append(_result('drop', new))
        results.append(_result('add', old))
    else:
        results.append(_result('drop', old))
        results.append(_result('add', new))

def _index(records, origin, name_normalizer):
    index = {}
    for record in records:
        _check_origin(record, origin)
        key = _lookup_key(record, name_normalizer)
        if key in index:
            if name_normalizer is None:
                raise ConstraintCompareError('duplicate constraint key ' + repr(key))
            else:
                raise ConstraintCompareError('normalized name collision for key ' + repr(key))
        index[key] = record
    return index

def _lookup_key(record, name_normalizer):
    if name_normalizer is None:
        return (record.schema, record.table, record.name)
    name = name_normalizer(record.name)
    if not isinstance(name, str) or not name:
        raise ConstraintCompareError('name_normalizer must return a non-empty str')
    return (record.schema, record.table, name)

def _check_origin(record, origin):
    if not isinstance(record, ConstraintRecord):
        raise ConstraintCompareError('expected a ConstraintRecord, got ' + type(record).__name__)
    if record.origin not in _ORIGINS:
        raise ConstraintCompareError('invalid record origin ' + repr(record.origin) + ': origin must be reflected or metadata')
    if record.origin != origin:
        raise ConstraintCompareError('record origin ' + repr(record.origin) + ' does not belong to the ' + origin + ' input')

def _sort_key(result):
    action_order = 0 if result['action'] == 'drop' else 1
    return (result['schema'] or '', result['table'], result['name'], action_order)

def _sql_equivalent(old_sql, new_sql, use_sqlite_sql):
    if not use_sqlite_sql:
        return old_sql == new_sql
    return canonical_sql(old_sql) == canonical_sql(new_sql)

def _result(action, record):
    return {'action': action, 'schema': record.schema, 'table': record.table, 'name': record.name, 'sql': record.sql}
