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
    tokens = _reduce_parentheses(tokens)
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
        if sql.startswith('--', index):
            newline = sql.find('\n', index + 2)
            index = length if newline < 0 else newline + 1
            continue
        if sql.startswith('/*', index):
            end = sql.find('*/', index + 2)
            if end < 0:
                raise ConstraintCompareError('unterminated block comment')
            index = end + 2
            continue
        if char in ("'", '"'):
            (text, index) = _scan_quoted(sql, index, char)
            tokens.append(('literal', text))
            continue
        tokens.append(('symbol', char))
        index += 1
    _validate_balance(tokens)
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

def _validate_balance(tokens):
    depth = 0
    for (kind, text) in tokens:
        if kind == 'symbol' and text == '(':
            depth += 1
        elif kind == 'symbol' and text == ')':
            depth -= 1
            if depth < 0:
                raise ConstraintCompareError('unbalanced parentheses')
    if depth:
        raise ConstraintCompareError('unbalanced parentheses')

def _reduce_parentheses(tokens):
    reduced = list(tokens)
    while _wraps_whole_expression(reduced):
        reduced = reduced[1:-1]
    return reduced

def _wraps_whole_expression(tokens):
    if len(tokens) < 2 or tokens[0] != ('symbol', '(') or tokens[-1] != ('symbol', ')'):
        return False
    depth = 0
    for (position, (kind, text)) in enumerate(tokens):
        if kind == 'symbol' and text == '(':
            depth += 1
        elif kind == 'symbol' and text == ')':
            depth -= 1
            if depth == 0:
                return position == len(tokens) - 1
    return False
