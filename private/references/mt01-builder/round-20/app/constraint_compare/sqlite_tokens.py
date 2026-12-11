"""Comparison keys for SQLite check predicates.

The normalization is deliberately lexical and bounded: only the documented token
and predicate identities are applied, never general SQL parsing or semantic
proof.
"""
from __future__ import annotations

def canonical_sql(sql):
    """Return the comparison key for one SQLite check predicate."""
    return ''.join(sql.split())
