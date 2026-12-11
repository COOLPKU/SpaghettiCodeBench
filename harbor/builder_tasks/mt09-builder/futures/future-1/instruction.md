# Future 1 — Depth cap for frame trees and profile queries

The canonical app ships the `stackprofile` package: weighted sample records,
frame trees with a synthetic `<root>` node, inclusive/self costs and hits,
reports, pruning, merging and profile round trips. This future adds exactly one
behavior: an optional `max_depth` that caps how deep stacks are resolved, and
that every tree-based entry point must honor the same way.

## Required behavior

`max_depth` is an optional keyword argument, default `None`, on these existing
functions:

- `build_tree(samples, max_depth=None)`
- `profile_report(profile, max_depth=None, **options)` (every other option is
  still forwarded to `tree_report` unchanged)
- `profile_hits(profile, name, max_depth=None)`
- `profile_inclusive_time(profile, name, max_depth=None)`
- `profile_self_time(profile, name, max_depth=None)`
- `profile_frame_names(profile, max_depth=None)`

Meaning: the root is at depth zero (as for `walk_tree`), so a frame at position
`k` of a stack (first frame is `1`) sits at depth `k`. With `max_depth=d`, every
record's stack is cut to its first `d` frames before the tree is built, and the
tree is then exactly `build_tree` of the cut records:

- frames deeper than `d` do not exist in the result: `find_frame`-style lookups
  such as `profile_hits(p, "deep_name", max_depth=d)` return `0` (or `0.0` for
  the time queries), and `profile_frame_names` does not list them;
- the full duration of a record is still counted: the deepest kept frame of a
  cut record receives it as `self_time`, and `inclusive_time` of every kept
  ancestor and of the root is unchanged;
- a kept frame's `hits` count the records whose cut stack contains it; records
  that were cut to the same path share one node, so sibling order is still
  first appearance of the cut path;
- `max_depth=0` yields only the `<root>` node, whose `self_time` is the total
  duration and whose `hits` is the number of records;
- `max_depth=None`, and any `max_depth` at least as large as the longest stack,
  give exactly the canonical result.

Reports, `flatten_tree`, `walk_tree`, `prune_tree` and `prune_by_cost` on a
depth-capped tree behave as for any tree. Stored profile records and the
caller's samples are never changed, and the same profile can be queried with
different caps.

## Errors

`max_depth` must be `None` or a nonnegative `int` that is not a `bool`;
anything else (`-1`, `True`, `1.0`, `"2"`) raises `ValueError`. This is checked
by every function above even when the profile or sample list is empty. The
canonical `ValueError` for malformed samples is unchanged.

## Regression scope

Unchanged canonical behavior: sample validation, `walk_tree(tree, max_depth)`,
ranking with ties, `limit`, `include_zero`, `by`, pruning, merging, profile
JSON/mapping round trips and all calls that do not pass `max_depth`.
