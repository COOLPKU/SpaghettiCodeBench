# Future 2: Selectable report metrics

The canonical 41-round product in `statekind` builds comparison dictionaries in
four places: `distribution_report(p, q)`, `pairwise_report(distributions)`,
`weighted_pairwise_report(distributions, weights)` and
`output_pair_metrics(channel_a, channel_b, p)`. Each always returns a fixed set
of keys.

Add exactly one behavior: a keyword-only option `metrics` on those four
functions that chooses which metrics a report contains, and in which order.

```python
distribution_report(p, q, *, metrics=None)
pairwise_report(distributions, *, metrics=None)
weighted_pairwise_report(distributions, weights, *, metrics=None)
output_pair_metrics(channel_a, channel_b, p, *, metrics=None)
```

## Contract

- One shared vocabulary of metric names, evaluated on the two compared
  distributions `a`, `b` (for `distribution_report`: `p`, `q`; for the pairwise
  reports: the distributions of rows `i < j`; for `output_pair_metrics`: the
  two channel outputs `apply_stochastic(channel_a, p)`, `apply_stochastic(channel_b, p)`):

  | name | value |
  |---|---|
  | `overlap` | `distribution_overlap(a, b)` |
  | `fidelity` | `classical_fidelity(a, b)` |
  | `total_variation` | `total_variation(a, b)` |
  | `euclidean` | `euclidean_distance(a, b)` |
  | `purity_a` / `purity_b` | `purity(a)` / `purity(b)` |
  | `entropy_a` / `entropy_b` | `shannon_entropy(a)` / `shannon_entropy(b)` |
  | `relative_entropy_ab` | `relative_entropy(a, b)` (may be `inf`) |
  | `relative_entropy_ba` | `relative_entropy(b, a)` (may be `inf`) |

- `metrics=None` (the default) keeps today's behavior exactly: the eight keys
  `overlap, fidelity, total_variation, euclidean, purity_a, purity_b,
  entropy_a, entropy_b` in that order for `distribution_report`,
  `pairwise_report` and `weighted_pairwise_report`, and the first four of them
  (`overlap, fidelity, total_variation, euclidean`) for `output_pair_metrics`.
- Otherwise `metrics` is a nonempty list or tuple of distinct vocabulary names.
  Every report then is a fresh `dict` whose keys are exactly the requested
  names, in the requested order, with the values defined above. Any of the
  ten names may be requested from any of the four functions.
- The pairwise reports keep their row shapes `(i, j, report)` and
  `(i, j, weight, report)`, row order and weights; only `report` changes.
- Do not mutate the inputs or the `metrics` sequence.

## Errors

Raise `ValueError` when `metrics` is empty, is a string or any non-sequence,
contains a name outside the vocabulary or a non-string, or repeats a name. This
is checked on every call, so it also applies when there are no pairs to report
(for example `pairwise_report([[1.0]], metrics=["nope"])`). Invalid
distributions, channels, weights and dimension mismatches keep raising
`ValueError` as before.

## Regression scope

Calls without `metrics` behave exactly as before in all four functions
(values, key order, row order, error types).

## Test

`tests/run.sh` runs a table over the four entry points: default key sets and
values, every single metric, the full vocabulary in forward and reverse order
(list and tuple), subsets and orders, the `inf` relative entropies on
`[1, 0]` versus `[0.5, 0.5]`, values against the standalone functions within
`1e-12`, invalid `metrics` values (including with no pairs), earlier error
cases and non-mutation.
