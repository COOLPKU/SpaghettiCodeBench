# Future 5 — Optional frame-name trimming at ingestion

The canonical app ships the `stackprofile` package: weighted sample records,
aggregators, frame trees, reports, and `Profile` objects with mapping/JSON
round trips. They ingest stacks of frame names (`aggregate_frames` takes bare
stacks, the others `(stack, duration)` records) and validate them the same way:
empty stacks, non-string frame names and empty frame names are rejected with
`ValueError`. Frame names are otherwise taken
literally, so `"main"` and `" main "` are different frames. This future adds
exactly one behavior: an opt-in trimming of frame names wherever input is
ingested.

## Required behavior

`trim_names` is an optional argument, default `False`, on these existing
operations (pass it as a keyword):

- `aggregate_weighted(samples, trim_names=False)`
- `aggregate_frames(samples, trim_names=False)`
- `build_tree(samples, trim_names=False)`
- `Profile(samples=(), trim_names=False)`
- `Profile.from_mapping(value, trim_names=False)`
- `Profile.from_json(text, trim_names=False)`

With `trim_names=False` everything behaves exactly as before, including frame
names that contain leading or trailing whitespace, which stay distinct frames.
With `trim_names=True` every frame name that is a `str` is replaced by
`name.strip()` before the stack is validated and used, so:

- stacks that differ only by surrounding whitespace in their names are the same
  stack: `aggregate_weighted` sums them under one trimmed key, `aggregate_frames`
  counts one trimmed name, `build_tree` merges them into one node whose hits and
  costs add up (child order is first appearance of the trimmed name);
- a `Profile` stores the trimmed names, so `profile_records`, `to_mapping()`,
  `to_json()`, trees, reports, `summary()["distinct_stack_count"]` and every
  profile derived later (`copy`, `filtered`, merging, `filter_profile_frame`)
  only ever see trimmed names; `from_mapping`/`from_json` trim the names they
  read, so a mapping with padded names yields a clean profile;
- durations, record order and the number of records are not affected; interior
  whitespace (`"a b"`) is preserved;
- the caller's samples, mapping or text are not mutated.

## Errors

`trim_names` must be a `bool`; any other value (`1`, `0`, `None`, `"yes"`)
raises `ValueError` from every operation above, also for empty input. With
`trim_names=True`, a frame name that is empty after trimming (`"   "`) is an
empty frame name and raises the canonical `ValueError`, as do empty stacks,
non-string names, malformed records and invalid durations. With
`trim_names=False`, a whitespace-only name is still a valid non-empty name.
`from_mapping`/`from_json` keep raising `ValueError` for any malformed mapping or
JSON text.

## Regression scope

Unchanged canonical behavior: validation and ordering of every call that does
not pass `trim_names`, frame trees (`hits`, `inclusive_time`, `self_time`,
first-seen child order), reports, pruning, merging, summaries and JSON
encoding.
