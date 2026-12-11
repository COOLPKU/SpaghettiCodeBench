# Ignore allowlisted extra input keys

The canonical `recordcraft` product rejects every undeclared input key with
`StructureError("unknown field", (key,))`, reporting the first undeclared key
in sorted order. Callers migrating historical payloads need to drop a small,
explicitly named set of legacy keys without relaxing that guarantee.

## Requirement

Allow a record class to declare `__ignore_extra__ = ("legacy", ...)`. Those
listed *input* keys are dropped before the unknown-key check instead of
raising. Every key that is not a declared field (or alias) and not listed in
`__ignore_extra__` must still raise `StructureError` exactly as before, with
`message == "unknown field"` and `path == (first_key_in_sorted_order,)`.

## Observable contract

- `__ignore_extra__` is read from the target class only; nested records use
  their own class metadata.
- Listed keys are external key strings, compared with the same names the input
  mapping uses; a listed key may therefore also be a field alias.
- Ignored values are never inspected, converted, or type-checked.
- Ignored keys do not enter the constructor and do not appear in the record.
- The allowlist is consulted only when it is declared; a record without
  `__ignore_extra__` keeps rejecting all undeclared keys.
- Declaration must be a tuple or list of `str`. Any other shape (including a
  bare string) raises `StructureError("__ignore_extra__ must be a tuple of
  strings")` with `path == ()` before any field is processed.

## Regression scope

Unchanged: unknown-key rejection for unlisted keys (including the sorted-first
key path), `__aliases__` input keys, exact `int`/`str`/`bool`/`float` checks,
`object` passthrough, defaults, nested records, tagged unions, `unstructure`,
and the inspection helpers.
