"""Comparison keys for SQLite check predicates.

The normalization is deliberately lexical and bounded: only the documented token
and predicate identities are applied, never general SQL parsing or semantic
proof.
"""
from __future__ import annotations
from .errors import ConstraintCompareError
_OPERATORS = ('||', '<<', '>>', '<=', '>=', '<>', '!=', '==', '<', '>', '=', '+', '-', '*', '/', '%', '&', '|', '~')
_BOOLEAN_WORDS = ('and', 'or', 'not', 'is', 'in', 'like', 'between', 'then', 'else', 'when', 'case', 'where')
_ATOMS = ('word', 'ident', 'string', 'number')

def canonical_sql(sql):
    """Return the comparable token tuple for one SQLite check predicate."""
    tokens = _scan(sql)
    tokens = _alias_tokens(tokens)
    tokens = _drop_unary_plus(tokens)
    tokens = _reduce_parentheses(tokens)
    return tuple((('word', text) if kind == 'ident' else (kind, text) for (kind, text) in tokens))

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
        if char == "'":
            (text, index) = _scan_delimited(sql, index, "'", True)
            tokens.append(('string', text))
            continue
        if char == '"':
            (text, index) = _scan_delimited(sql, index, '"', True)
            tokens.append(('ident', text))
            continue
        if char == '`':
            (text, index) = _scan_delimited(sql, index, '`', True)
            tokens.append(('ident', text))
            continue
        if char == '[':
            (text, index) = _scan_bracket(sql, index, True)
            tokens.append(('ident', text))
            continue
        if char.isdigit():
            (token, index) = _scan_number(sql, index)
            tokens.append(token)
            continue
        if char == '.' and index + 1 < length and sql[index + 1].isdigit():
            (token, index) = _scan_number(sql, index)
            tokens.append(token)
            continue
        if char.isalpha() or char == '_':
            start = index
            while index < length and (sql[index].isalnum() or sql[index] == '_'):
                index += 1
            tokens.append(('word', sql[start:index].casefold()))
            continue
        operator = _match_operator(sql, index)
        if operator is not None:
            tokens.append(('operator', operator))
            index += len(operator)
            continue
        tokens.append(('punct', char))
        index += 1
    _validate_balance(tokens)
    return tokens

def _scan_delimited(sql, index, delimiter, doubled):
    """Return the escaped content of one quoted token."""
    start = index + 1
    index = start
    length = len(sql)
    parts = []
    while index < length:
        if sql[index] == delimiter:
            if doubled and index + 1 < length and (sql[index + 1] == delimiter):
                parts.append(sql[start:index + 1])
                index += 2
                start = index
                continue
            parts.append(sql[start:index])
            return (''.join(parts), index + 1)
        index += 1
    raise ConstraintCompareError('unterminated quoted token')

def _scan_bracket(sql, index, doubled):
    """Return the escaped content of one bracket identifier."""
    start = index + 1
    index = start
    length = len(sql)
    parts = []
    while index < length:
        if sql[index] == ']':
            if doubled and index + 1 < length and (sql[index + 1] == ']'):
                parts.append(sql[start:index + 1])
                index += 2
                start = index
                continue
            parts.append(sql[start:index])
            return (''.join(parts), index + 1)
        index += 1
    raise ConstraintCompareError('unterminated bracket identifier')

def _match_operator(sql, index):
    for operator in _OPERATORS:
        if sql.startswith(operator, index):
            return operator
    return None

def _validate_balance(tokens):
    depth = 0
    for (kind, text) in tokens:
        if kind == 'punct' and text == '(':
            depth += 1
        elif kind == 'punct' and text == ')':
            depth -= 1
            if depth < 0:
                raise ConstraintCompareError('unbalanced parentheses')
    if depth:
        raise ConstraintCompareError('unbalanced parentheses')

def _reduce_parentheses(tokens):
    reduced = list(tokens)
    changed = True
    while changed:
        changed = False
        for position in range(len(reduced) - 2):
            if reduced[position] == ('punct', '(') and reduced[position + 2] == ('punct', ')') and (reduced[position + 1][0] in _ATOMS) and (not _operand_precedes(reduced, position)):
                reduced[position:position + 3] = [reduced[position + 1]]
                changed = True
                break
        if changed:
            continue
        if _wraps_whole_expression(reduced):
            reduced = reduced[1:-1]
            changed = True
    return reduced

def _operand_precedes(tokens, position):
    if position == 0:
        return False
    (kind, text) = tokens[position - 1]
    if kind == 'word':
        return text not in _BOOLEAN_WORDS
    return kind in ('ident', 'number', 'string') or (kind == 'punct' and text == ')')

def _wraps_whole_expression(tokens):
    if len(tokens) < 2 or tokens[0] != ('punct', '(') or tokens[-1] != ('punct', ')'):
        return False
    depth = 0
    for (position, (kind, text)) in enumerate(tokens):
        if kind == 'punct' and text == '(':
            depth += 1
        elif kind == 'punct' and text == ')':
            depth -= 1
            if depth == 0:
                return position == len(tokens) - 1
    return False

def _alias_tokens(tokens):
    aliased = []
    for (kind, text) in tokens:
        if kind == 'operator':
            if text in ('!=', '<>'):
                text = '<>'
            if text == '==':
                text = '='
        if kind == 'word' and text == 'isnull':
            aliased.append(('word', 'is'))
            aliased.append(('word', 'null'))
            continue
        if kind == 'word' and text == 'notnull':
            aliased.append(('word', 'is'))
            aliased.append(('word', 'not'))
            aliased.append(('word', 'null'))
            continue
        aliased.append((kind, text))
    return aliased

def _scan_number(sql, index):
    length = len(sql)
    start = index
    while index < length and sql[index].isdigit():
        index += 1
    if index < length and sql[index] == '.':
        index += 1
        while index < length and sql[index].isdigit():
            index += 1
    if index < length and sql[index] in 'eE':
        mark = index + 1
        if mark < length and sql[mark] in '+-':
            mark += 1
        digits_start = mark
        while mark < length and sql[mark].isdigit():
            mark += 1
        if mark == digits_start:
            return _scan_opaque(sql, start)
        index = mark
    if index < length and (sql[index].isalnum() or sql[index] in '_.'):
        return _scan_opaque(sql, start)
    return (('number', _canonical_number(sql[start:index])), index)

def _scan_opaque(sql, start):
    index = start
    while index < len(sql) and (sql[index].isalnum() or sql[index] in '_.'):
        index += 1
    return (('word', sql[start:index].casefold()), index)

def _canonical_number(text):
    """Return digits and decimal exponent, so spelling does not matter."""
    mantissa = text
    exponent = 0
    for marker in ('e', 'E'):
        if marker in mantissa:
            (mantissa, _, exponent_text) = mantissa.partition(marker)
            try:
                exponent = int(exponent_text)
            except ValueError:
                return text
            break
    (whole, _, fraction) = mantissa.partition('.')
    digits = (whole + fraction).lstrip('0')
    exponent -= len(fraction)
    significant = digits.rstrip('0')
    exponent += len(digits) - len(significant)
    if not significant:
        return '0e0'
    return significant + 'e' + str(exponent)

def _drop_unary_plus(tokens):
    reduced = []
    for (position, token) in enumerate(tokens):
        (kind, text) = token
        if kind == 'operator' and text == '+':
            if position + 1 < len(tokens) and tokens[position + 1][0] == 'number':
                previous = tokens[position - 1] if position else None
                if previous is None or previous[0] == 'operator' or previous == ('punct', '(') or (previous[0] == 'word' and previous[1] in _BOOLEAN_WORDS):
                    continue
        reduced.append(token)
    return reduced
