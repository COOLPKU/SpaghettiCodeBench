# Future 4 — A `hits` cost metric for reports and pruning

The canonical app ships the `stackprofile` package: weighted sample records,
frame trees whose nodes report `hits`, `inclusive_time` and `self_time`, ranked
`tree_report` rows with ties, `limit` and `include_zero`, `profile_report`,
`prune_by_cost`, merging and profile round trips. Today the cost metric of a
report is `inclusive_time` or `self_time`. This future adds exactly one
behavior: `hits` becomes a third, fully supported metric wherever a metric is
selected, and `prune_by_cost` learns to select one.

## Required behavior

- `tree_report(tree, by="hits", ...)` ranks rows by their `hits` count:
  descending, ties keep preorder, `limit` applies after ranking, and rows are
  the same row dicts as for the other metrics (`name`, `depth`, `hits`,
  `inclusive_time`, `self_time`). Rows with `hits == 0` are dropped unless
  `include_zero=True`, exactly as zero-cost rows are for the other metrics.
- `profile_report(profile, by="hits", ...)` ranks the profile's tree the same
  way, because it reports the profile's tree using `tree_report` behavior.
- `prune_by_cost(tree, minimum, by="inclusive_time")` gains a trailing optional
  `by`, one of `"inclusive_time"`, `"self_time"` or `"hits"`. A node is kept
  when its `by` value is greater than or equal to `minimum`; as before, the
  root and the ancestors of kept nodes are retained and the result is a deep
  copy. `minimum` is compared with the node's value of the selected metric, so
  with `by="hits"` a `minimum` of `2` keeps frames seen by at least two
  records. Without `by` the result is exactly the canonical inclusive-time
  pruning.
- The supplied tree and profile are never mutated. All of this works on trees
  built by `build_tree` and on trees returned by `prune_tree` or by
  `prune_by_cost` itself.

## Errors

A metric other than `inclusive_time`, `self_time` or `hits` (including `""`,
`"calls"` and non-strings) raises `ValueError` from `tree_report`,
`profile_report` and `prune_by_cost`, even for an empty tree. The canonical
`ValueError` for an invalid `limit` and for an invalid `minimum` (negative,
non-finite, boolean or non-numeric) is unchanged and applies to every metric.

## Regression scope

Unchanged canonical behavior: `by="inclusive_time"` and `by="self_time"` ranking
with ties, `limit`, `include_zero`, `profile_report` pass-through, default
`prune_by_cost(tree, minimum)`, `prune_tree`, tree costs/hits/child order,
merging and profile JSON round trips.
