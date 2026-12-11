# Future 5: Machine-readable error codes

The canonical 41-round product in `statekind` rejects every invalid input
with a plain `ValueError`, so callers can only tell failures apart by message
text.

Add exactly one behavior: a published exception class `StateKindError`
exported from `statekind`, a subclass of `ValueError`, whose instances carry a
string attribute `code` classifying why the call failed. Every rejection of an
invalid argument made by any existing public function must raise it with the
right code.

```python
from statekind import StateKindError
try:
    statekind.validate_distribution([0.2, 0.2])
except StateKindError as error:
    assert error.code == "normalization"
```

## Contract

`StateKindError` is a subclass of `ValueError` (so every earlier
`except ValueError` / `pytest.raises(ValueError)` keeps working) and
`error.code` is exactly one of these five lowercase strings. For a call that
violates exactly one of the rules below, the code is the one listed:

| `code` | when |
|---|---|
| `"sequence"` | an argument that must be a vector, a matrix, a matrix row or a permutation is a `str`, a `bytes`, or not iterable at all |
| `"entries"` | the right kind of container with unusable content: an empty vector, empty matrix or empty matrix row; in a probability vector, weights vector or channel, an entry that is not a finite real number (a `bool`, a `complex`, a string, `None`, NaN, infinity) or is negative; amplitudes that cannot be read as finite complex numbers (a string that is not a number, `None`, NaN, infinity); `pairwise_report([])` |
| `"normalization"` | the content is acceptable but a total is wrong: probabilities not summing to one, amplitudes without unit norm, channel columns not summing to one, `normalize_weights` with zero total |
| `"dimension"` | sizes do not fit: vectors or amplitude vectors of unequal length, a non-rectangular matrix, a channel whose input size differs from the vector, inner sizes of `compose_stochastic` that differ, a non-square channel in `stochastic_power`, members of an ensemble of unequal length, a number of weights different from the number of distributions |
| `"parameter"` | a scalar option is invalid: `alpha` of the Rényi entropies, `tol` of `support_size` and `phase_equivalent`, `exponent` of `stochastic_power`, `size` of `identity_stochastic`, or the contents of a `permutation_stochastic` argument (empty, repeated, out of range, non-integer) |

- The rule applies to all of: `validate_distribution`, `normalize_weights`,
  `distribution_overlap`, `classical_fidelity`, `total_variation`,
  `euclidean_distance`, `purity`, `shannon_entropy`, `renyi_entropy`,
  `support_size`, `maximum_probability`, `min_entropy`, `validate_amplitudes`,
  `pure_overlap`, `pure_fidelity`, `pure_trace_distance`, `phase_equivalent`,
  `validate_diagonal_state`, `diagonal_overlap`, `diagonal_fidelity`,
  `diagonal_trace_distance`, `diagonal_euclidean_distance`, `diagonal_purity`,
  `diagonal_entropy`, `diagonal_renyi_entropy`, `dephase_amplitudes`,
  `measurement_probabilities`, `relative_entropy`, `validate_stochastic`,
  `apply_stochastic`, `compose_stochastic`, `identity_stochastic`,
  `permutation_stochastic`, `mix_distributions`, `stochastic_power`,
  `channel_output`, `output_entropy`, `output_pair_metrics`,
  `distribution_report`, `pairwise_report`, `weighted_pairwise_report`.
- The code describes the argument being rejected wherever it sits: a bad
  second vector, a bad weights vector, a bad ensemble member or a bad
  channel inside `output_pair_metrics` all give the code of the rule they break.
- No error message text is specified. Valid calls, results and the cases that
  already raised `ValueError` are unchanged; do not mutate inputs.

## Regression scope

Every successful call returns exactly what it returned before, and every call
that failed before still fails with a `ValueError` (now a `StateKindError`).

## Test

`tests/run.sh` runs a table of single-fault invalid calls for all functions
above and checks `isinstance(error, StateKindError)`, `isinstance(error,
ValueError)` and the exact `code` for each, plus that valid calls and published
results are unchanged.
