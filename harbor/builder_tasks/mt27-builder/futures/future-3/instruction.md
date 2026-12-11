# Future 3 — Replacement channel

`channelkit` is complete (rounds 1-41). It provides Kraus-family constructors,
`apply_kraus`, `matrix_trace`, and `basis_matrix`.

Add exactly one channel constructor: the replacement channel that maps every
input operator to `trace(operator) * state`, with output dimension possibly
different from the input dimension.

## API

```python
replacement_channel(state, input_dim)
```

- `input_dim` is a positive integer, validated like `matrix_dimension`.
- `state` is a nonempty square `output_dim`-by-`output_dim` matrix that must be
  diagonal with nonnegative real diagonal entries; every off-diagonal entry must
  be zero (within `1e-12`). Supporting a general state would require a matrix
  square root/eigendecomposition, which this product deliberately excludes.
- The function returns a Kraus family of `output_dim * input_dim` operators,
  each `output_dim`-by-`input_dim`, such that for every `input_dim`-by-`input_dim`
  operator `X`:

```python
apply_kraus(X, replacement_channel(state, input_dim)) == matrix_trace(X) * state
```

When `state` has unit trace the returned family is trace preserving. When
`state` is not normalised, the input trace still multiplies every entry exactly.

## Errors

Raise `ValueError` when `state` is empty or non-square, when any diagonal entry
is negative or has a nonzero imaginary part, when any off-diagonal entry is
nonzero, or when `input_dim` is not a positive integer (booleans, floats, and
non-integers are rejected).

## Regression scope

Every existing channel constructor, `apply_kraus`, `is_trace_preserving`,
`partial_trace_second`, and `computational_measurement` keep their behavior.
Inputs are never mutated and returned matrices are fresh nested lists.

## Test

`tests/run.sh` runs from the candidate app tree and checks the exact
`trace == 5` scaling into a three-dimensional state, zero-trace collapse, the
`input_dim`-by-`output_dim` Kraus shapes, trace preservation of a normalised
state, rejection of non-diagonal/negative/rectangular and invalid dimensions,
and unchanged canonical helpers.
