# Future 2 — Bare matrix Kraus family

`channelkit` is complete (rounds 1-41). `apply_kraus(operator, kraus)` applies a
list of Kraus operators to `operator` as `sum(k @ operator @ k.conj().T)`.
`kraus_dimensions` describes an explicit family.

Add exactly one argument-shape convenience: a single bare two-dimensional
matrix is accepted wherever a one-element Kraus family is expected.

## API

```python
apply_kraus(operator, kraus)
```

`kraus` may be either:

- an explicit family: a nonempty sequence whose elements are matrices (nested
  sequences of scalars), as before; or
- a bare matrix: a nonempty rectangular sequence of rows whose entries are
  scalars. It is treated as the one-element family `[matrix]`.

`apply_kraus(operator, K)` and `apply_kraus(operator, [K])` must return equal
nested lists. The bare form supports rectangular operators; for example a
`2`-by-`3` `K` may be applied to a `3`-by-`3` operator, yielding a `2`-by-`2`
result.

## Errors

Raise `ValueError` when the family is empty, when the argument is a flat
sequence of scalars rather than a matrix, or when a bare matrix's rows are not
all the same length. Explicit families must keep rejecting malformed shapes.

## Regression scope

Applying explicit Kraus families, the empty-family error, every channel
constructor, and `kraus_dimensions` keep their current behavior. Inputs are
never mutated and results are fresh nested lists.

## Test

`tests/run.sh` runs from the candidate app tree and compares bare and
one-element-list application on several operators, checks a rectangular bare
operator, checks rejection of empty/flat/ragged input, and checks unchanged
`kraus_dimensions`.
