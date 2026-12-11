# Future 4: Row-stochastic channel orientation

The canonical 41-round product in `statekind` represents a classical channel
as a column-stochastic matrix: entry `channel[i][j]` is the probability of
output `i` given input `j`, every column sums to one, and
`apply_stochastic(channel, p)` returns `q_i = sum_j channel[i][j] * p_j`.

Add exactly one behavior: a keyword-only option `orientation` on every
function that consumes or produces such a matrix, so that the same channel can
also be given in the transposed, row-stochastic convention.

```python
validate_stochastic(matrix, *, orientation="column")
```

## Contract

- `orientation` is `"column"` (default; today's convention) or `"row"`.
- With `"row"` a channel is a nonempty rectangular matrix of finite
  nonnegative real numbers in which **every row** sums to one (absolute
  tolerance `1e-12`); `channel[i][j]` is the probability of output `j` given
  input `i`. A row-oriented matrix `R` describes exactly the channel of the
  column-oriented matrix `transpose(R)`.
- Every result is defined by transposition: for `orientation="row"` the
  functions return what the `"column"` call returns for the transposed
  channel(s), with matrix results transposed back.

  | function | with `orientation="row"` |
  |---|---|
  | `validate_stochastic(R)` | fresh rows, checked as row-stochastic |
  | `apply_stochastic(R, p)` | `apply_stochastic(transpose(R), p)`; `p` has one entry per **row** of `R` |
  | `compose_stochastic(after_R, before_R)` | `transpose(compose_stochastic(transpose(after_R), transpose(before_R)))` |
  | `stochastic_power(R, n)` | square `R`; row-oriented result of the `n`-th power of the channel |
  | `channel_output(R, p)`, `output_entropy(R, p)` | as `apply_stochastic` / entropy of its output |
  | `output_pair_metrics(R_a, R_b, p)` | both channels row-oriented, metrics of both outputs |
  | `identity_stochastic(size)` | the identity (same matrix either way) |
  | `permutation_stochastic(perm)` | `transpose(permutation_stochastic(perm))` |

- Both channels of `compose_stochastic` and `output_pair_metrics` use the one
  `orientation` given. Orientation is per call; it is never inferred from the
  matrix, and a matrix valid only in the other orientation is rejected.
- The option is accepted by exactly these nine functions:
  `validate_stochastic`, `apply_stochastic`, `compose_stochastic`,
  `stochastic_power`, `channel_output`, `output_entropy`,
  `output_pair_metrics`, `identity_stochastic`, `permutation_stochastic`.
- Do not mutate inputs.

## Errors

Raise `ValueError` when `orientation` is anything other than the strings
`"column"` or `"row"` (case-sensitive; `None`, numbers, booleans, lists are
invalid), even if all other arguments are valid. In `"row"` mode a matrix
whose rows do not sum to one, a mismatched input dimension (`len(p)` must equal
the number of rows), incompatible compose dimensions, a non-square power, and
all other earlier invalid-input cases keep raising `ValueError`.

## Regression scope

Without `orientation`, or with `orientation="column"`, every function behaves
exactly as before.

## Test

`tests/run.sh` runs a table over the nine functions with rectangular
(`2x3` / `3x2`) and square channels in both orientations, comparing every
result with the column call on the transposed channel; matrices valid only in
the other orientation, invalid `orientation` values at each function, row-mode
dimension and sum errors, non-mutation and default-orientation regressions.
