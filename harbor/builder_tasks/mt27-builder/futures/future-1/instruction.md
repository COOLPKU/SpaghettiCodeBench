# Future 1 — Reject non-finite matrix entries everywhere

`channelkit` is complete (rounds 1-41). Round 11 requires `unitary_channel` to
validate that its input is finite, but most other helpers silently propagate
`nan` and `inf` (for example `is_trace_preserving` returns `False` and
`matrix_trace` returns `nan`). Make non-finite entries an input error everywhere
a matrix is consumed.

This is one cross-cutting policy; no new function or argument is added.

## Policy

An entry is *non-finite* when its real part or its imaginary part is `nan`,
`inf` or `-inf` (so `float("nan")`, `float("inf")`, `complex(1, float("nan"))`
and `complex(0, float("inf"))` are all non-finite). Every function below must
raise `ValueError` when **any** entry of **any** matrix operand is non-finite,
whether or not that entry would influence the result (for example an
off-diagonal entry passed to `matrix_trace`). The error is raised before a
result is produced, and the arguments are not mutated.

Matrix operands (a bare matrix, or each operator of a Kraus family, each
operand of a two-operand function):

- `adjoint`, `tensor_product`, `matrix_trace`, `matrix_multiply`,
  `frobenius_norm_squared`, `normalize_state_trace`, `partial_trace_second`,
  `diagonal_matrix` (its `values`), `choi_trace`, `choi_to_superoperator`,
  `superoperator_to_choi`, `apply_superoperator` (both the superoperator and
  the operator), `apply_choi` (both the Choi matrix and the operator),
  `unitary_channel`.

Kraus families (every operator of every family argument, and the operator
argument of `apply_kraus`):

- `apply_kraus`, `kraus_dimensions`, `kraus_completeness`,
  `is_trace_preserving`, `require_trace_preserving`, `is_trace_nonincreasing`,
  `is_unital`, `kraus_to_choi`, `adjoint_kraus`, `compose_kraus` (both
  families), `tensor_kraus` (both families), `action_on_basis`,
  `validate_channel`, `channel_power`.

## Unchanged behavior

Finite input, including very large finite values (`1e300`) and finite complex
values, gives exactly the results published in rounds 1-41. Existing
`ValueError` cases (empty, ragged, rectangular where square is required,
mismatched dimensions, invalid exponent, ...) keep raising `ValueError`.
Predicates such as `is_trace_preserving` and `is_unital` raise for non-finite
input instead of returning `False`.

## Test

`tests/run.sh` runs from the candidate app tree with `${PYTHON:-python3}`. It
is table-driven over every function listed above: each function is called with
a finite entry (published result unchanged, arguments unmodified) and with
seven non-finite values placed in each operand at an entry the computation does
not necessarily read (`ValueError`, arguments unmodified), followed by a few
finite-extreme checks and the published shape-error cases.
