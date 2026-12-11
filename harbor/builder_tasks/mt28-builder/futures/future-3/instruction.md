# Future 3: Labeled ensembles

The canonical 41-round product in `statekind` treats an ensemble of
distributions as a sequence: `mix_distributions(distributions, weights)`,
`pairwise_report(distributions)` and `weighted_pairwise_report(distributions,
weights)` identify members only by position, and the pairwise rows are keyed
by the integer indexes `i < j`.

Add exactly one behavior: these three functions also accept an ensemble given
as a mapping from labels to distributions, so that members are identified by
their labels instead of by positions.

## Contract

- `distributions` may be any `collections.abc.Mapping` (not only `dict`; a
  read-only mapping such as `types.MappingProxyType` must work). Keys are
  arbitrary hashable labels, values are distributions. The ensemble order is
  the mapping's iteration order; labels are never sorted or reinterpreted
  (integer labels are labels, not positions).
- `weights` for a mapping ensemble must be a mapping whose keys are exactly
  the labels of `distributions`, in any order. Weight values are validated
  with the existing weight rules (a probability vector once taken in ensemble
  order), and each weight belongs to the member with the same label.
- `pairwise_report(mapping)` returns rows `(label_i, label_j, report)` for
  every pair with `i < j` in ensemble order, where `report` is the existing
  `distribution_report` of the two members and the labels are the original
  key objects. A one-member mapping gives `[]`.
- `weighted_pairwise_report(mapping, weights_mapping)` returns rows
  `(label_i, label_j, weight, report)` in the same order, with
  `weight = weights_mapping[label_i] * weights_mapping[label_j]`.
- `mix_distributions(mapping, weights_mapping)` returns the same list as the
  sequence call on the members and weights taken in ensemble order.
- Ensembles given as sequences behave exactly as before, with integer indexes
  as row keys.
- Do not mutate the mappings or the distributions inside them.

## Errors

Raise `ValueError` when: the mapping ensemble is empty; `weights` is not a
mapping for a mapping ensemble, or is a mapping for a sequence ensemble; the
weight labels differ from the distribution labels (missing or extra keys, even
if the counts agree); any distribution or weight is invalid; or member
dimensions differ. All earlier errors stay `ValueError`.

## Regression scope

Calls with sequence ensembles behave exactly as before in the three
functions, including row shapes, order, weights and error types.

## Test

`tests/run.sh` runs a table over the three entry points with string, integer
and mixed-type labels in non-sorted order, weights given in a different key
order, a `MappingProxyType` and a custom `Mapping`, and compares rows with the
sequence-based call on the same members; label/weight mismatches, empty and
one-member ensembles, invalid values, non-mutation and sequence regressions are
checked at every entry point.
