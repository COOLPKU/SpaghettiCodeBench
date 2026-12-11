# Future 3 — Coalescing repeated stacks in derived profiles

The canonical app ships the `stackprofile` package: validated weighted sample
records held in a `Profile`, plus operations that build a new profile from
existing ones (merging, duration and frame filters, copies), frame trees with
hits and costs, reports and summaries. This future adds exactly one behavior: an
optional `coalesce` step that every profile-producing operation can apply to
its result.

## Required behavior

`coalesce` is an optional argument, default `False`, on these existing
operations (a keyword in every call form):

- `merge_profiles(left, right, coalesce=False)` and
  `merge_profiles(profiles, coalesce=False)` for an iterable of profiles
  (`coalesce` is keyword-only here, after the positional profiles)
- `merge_profile_sequence(profiles, coalesce=False)`
- `Profile.filtered(min_duration=0.0, max_duration=None, coalesce=False)`
- `filter_profile_frame(profile, name, coalesce=False)`
- `Profile.copy(coalesce=False)`

With `coalesce=False` every operation behaves exactly as before. With
`coalesce=True` the operation first computes the records it would normally
return (merge concatenation, duration/frame filtering, plain copy), and then
replaces all records that have the same stack by a single record:

- the merged record sits at the position of the first record with that stack,
  so the relative order of first appearances is unchanged;
- its duration is the sum of the durations of all records with that stack,
  added in record order;
- stacks that occur once, and the records of different stacks, are untouched.

The filtering happens before coalescing: for `filtered(min_duration=2.0,
coalesce=True)` records under the threshold are discarded first and are never
added into a coalesced record. The result is an ordinary new `Profile`: its
`summary()["sample_count"]` and every frame's `hits` count coalesced records
once, its `total_duration` equals the total of the records it was derived from,
`summary()["distinct_stack_count"]` and report costs are unchanged, and it
round-trips through `to_mapping()`/`to_json()`. Operands and the supplied
sequences are not mutated, and the result never aliases them.

## Errors

`coalesce` must be a `bool`; anything else (`1`, `0`, `None`, `"yes"`) raises
`ValueError`, in every operation above, also when the inputs or the result would
be empty. Canonical errors are unchanged and still apply together with
`coalesce=True`: duration thresholds for `filtered`, and sample validation.

## Regression scope

Unchanged canonical behavior: merge order and operand immutability,
empty-iterable merges, `filtered` thresholds and inclusive bounds,
`stacks_containing`, `Profile.copy` independence, trees, reports, pruning,
summaries and mapping/JSON round trips for every call that does not pass
`coalesce`.
