# Future 5 — Measurement instruments as Kraus families

`channelkit` is complete (rounds 1-41). `computational_measurement(size)`
(round 26) returns a `dict` from outcome labels to one-element Kraus families,
but none of the operations that consume a Kraus family accept it; callers have
to flatten it by hand. Make such a mapping usable wherever a Kraus family is
expected.

This is one cross-cutting argument shape; it adds no new function.

## Contract

An *instrument* is a `dict` whose values are Kraus families (nonempty lists of
operators). Wherever an operation expects a Kraus family it also accepts an
instrument. The instrument stands for the explicit family obtained by
concatenating its outcome families in **ascending key order** (`sorted(keys)`;
keys are mutually orderable, e.g. all integers or all strings), keeping the
operators of each outcome in their listed order. So
`{2: [C], 0: [A, B], 1: [D]}` means `[A, B, D, C]`, and
`computational_measurement(n)` means `dephasing_channel(n)`.

Every one of these operations must give, for an instrument, exactly the result
(or `ValueError`) it gives for the corresponding explicit family:

- `apply_kraus`, `kraus_dimensions`, `kraus_completeness`,
  `is_trace_preserving`, `require_trace_preserving`, `is_trace_nonincreasing`,
  `is_unital`, `kraus_to_choi`, `adjoint_kraus`, `compose_kraus` (either or
  both families), `tensor_kraus` (either or both families), `action_on_basis`,
  `validate_channel`, `channel_power`.

Operations that return a family always return a plain `list`, never a `dict`.
`require_trace_preserving(instrument)` returns the instrument it was given,
unchanged. The instrument and its outcome families are never mutated, and
results never alias them. Explicit lists keep working exactly as before.

## Errors

`ValueError` when the instrument is empty (`{}`), when any outcome family is
empty (even if other outcomes are not), and for every error the corresponding
explicit family raises (mixed operator shapes, ragged operators, ...).

## Regression scope

Every operation above behaves as published in rounds 1-41 for explicit
families, including the empty-list `ValueError`. `computational_measurement`
is unchanged.

## Test

`tests/run.sh` runs from the candidate app tree with `${PYTHON:-python3}`. It
is table-driven over the fourteen operations (both family positions of
`compose_kraus` and `tensor_kraus`, exponents 2 and 0 for `channel_power`)
and five instruments (a 3-outcome measurement, reversed integer keys, string
keys, multi-operator outcomes inserted out of key order, and a rectangular 2-to-1
instrument): each operation must match its explicit-family result, leave the
instrument unmodified and return fresh lists. It also pins published values
(for example `adjoint_kraus` of the 2-by-2 matrix-unit instrument `{2: [E11], 0: [E00, E01], 1: [E10]}` returns `[E00, E10, E01, E11]`)
and checks the invalid-instrument errors for every operation.
