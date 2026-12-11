"""Comparison keys for SQLite check predicates.

The normalization is deliberately lexical and bounded: only the documented token
and predicate identities are applied, never general SQL parsing or semantic
proof.
"""
from __future__ import annotations
from .errors import ConstraintCompareError

def canonical_sql(sql):
    """Return the comparable token tuple for one SQLite check predicate."""
    tokens = _scan(sql)
    return tuple(tokens)

def _scan(sql):
    tokens = []
    index = 0
    length = len(sql)
    while index < length:
        char = sql[index]
        if char.isspace():
            index += 1
            continue
        if char in ("'", '"'):
            (text, index) = _scan_quoted(sql, index, char)
            tokens.append(('literal', text))
            continue
        tokens.append(('symbol', char))
        index += 1
    return tokens

def _scan_quoted(sql, index, delimiter):
    """Return one quoted token exactly as written, including its delimiters."""
    start = index
    index += 1
    length = len(sql)
    while index < length:
        if sql[index] == delimiter:
            if index + 1 < length and sql[index + 1] == delimiter:
                index += 2
                continue
            return (sql[start:index + 1], index + 1)
        index += 1
    raise ConstraintCompareError('unterminated quoted literal')
