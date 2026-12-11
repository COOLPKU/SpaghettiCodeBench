# Future 1: Configurable normalization tolerance

The canonical 41-round product in `statekind` validates probability vectors,
pure-state amplitude vectors and column-stochastic channels. Every such check
that a total equals one (probabilities sum to one, amplitudes have unit norm,
channel columns sum to one) uses the fixed absolute tolerance `1e-12`.

Add exactly one behavior: a per-call, keyword-only option `sum_tol` that
replaces that tolerance.

```python
validate_distribution(values, *, sum_tol=1e-12)
```

## Contract

- `sum_tol` is keyword-only with default `1e-12`, so every existing call keeps
  its meaning. It replaces the absolute tolerance of **every** "sums to one /
  unit norm" check performed while computing that call, including checks on
  inputs, on weights, and on intermediate results (for example the outputs of
  a channel that are compared afterwards, or repeated channel compositions).
- `sum_tol` must be a finite real number (not a `bool`) that is `>= 0`.
  Anything else raises `ValueError`, even when all other arguments are valid.
  `sum_tol=0` demands an exact sum.
- Accepted values are validated, not renormalized: `validate_distribution`,
  `validate_diagonal_state`, `validate_amplitudes` and `validate_stochastic`
  return the given numbers unchanged (as fresh lists/complex numbers), and
  every other function computes from the numbers as given.
- The option is per call; it must not change the behavior of later calls.
- Do not mutate input sequences.

Functions that accept `sum_tol` (every existing public function that
validates a probability vector, amplitude vector or stochastic matrix):
`validate_distribution`, `distribution_overlap`, `classical_fidelity`,
`total_variation`, `euclidean_distance`, `purity`, `shannon_entropy`,
`renyi_entropy`, `support_size`, `maximum_probability`, `min_entropy`,
`validate_amplitudes`, `pure_overlap`, `pure_fidelity`, `pure_trace_distance`,
`phase_equivalent`, `validate_diagonal_state`, `diagonal_overlap`,
`diagonal_fidelity`, `diagonal_trace_distance`, `diagonal_euclidean_distance`,
`diagonal_purity`, `diagonal_entropy`, `diagonal_renyi_entropy`,
`dephase_amplitudes`, `measurement_probabilities`, `relative_entropy`,
`validate_stochastic`, `apply_stochastic`, `compose_stochastic`,
`mix_distributions`, `stochastic_power`, `channel_output`, `output_entropy`,
`output_pair_metrics`, `distribution_report`, `pairwise_report`,
`weighted_pairwise_report`. (`normalize_weights`, `identity_stochastic` and
`permutation_stochastic` perform no such check and are unchanged.) Their other
parameters (`alpha`, `tol`, `exponent`, ...) keep their meaning and positions.

## Errors

`ValueError` as before for invalid vectors, matrices, dimensions, and other
parameters, and now also for an invalid `sum_tol`. A total that is further
from one than `sum_tol` is rejected.

## Regression scope

Without `sum_tol` every function behaves exactly as before: values, error
types, dimension checks, `normalize_weights`, `identity_stochastic`,
`permutation_stochastic`, and the key order of `distribution_report` and
row order of the pairwise reports.

## Test

`tests/run.sh` runs a table over all 38 functions listed above: results with
and without an explicit tolerance on valid inputs are identical; inputs whose
total is off by `3e-9` are rejected by default and with `sum_tol=1e-12`,
accepted with `sum_tol=1e-6` with results within `1e-6` of the exact-input
result, and still rejected when off by `1e-3`; invalid `sum_tol` values raise;
inputs are not mutated; and earlier errors and canonical results are unchanged.
