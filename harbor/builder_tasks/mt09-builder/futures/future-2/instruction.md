# Future 2 — Optional profile title carried through derivation and serialization

The canonical app ships the `stackprofile` package: validated weighted sample
records held in a `Profile`, with mapping/JSON round trips, copies, duration
filters, frame filters, merging and summaries. This future adds exactly one
behavior: a `Profile` can carry an optional human-readable title that survives
the operations that derive one profile from another and the serialized forms.

## Required behavior

- `Profile(samples=(), title=None)` gains a trailing optional `title`
  (positional or keyword). The profile exposes it as the attribute `profile.title`,
  which is `None` when no title was given and is never changed afterwards.
- A title is a non-empty `str`. It is independent of the records: samples,
  `profile_records`, trees and reports are identical with or without a title.
- `to_mapping()` returns `{"version": 1, "samples": [...]}` exactly as before
  when `title is None`. When a title is set the mapping additionally has the key
  `"title"` holding the title (and no other new key). `to_json()` is the same
  compact, sorted-key JSON encoding of that mapping.
- `Profile.from_mapping(value)` and `Profile.from_json(text)` accept the
  optional `"title"` key and restore `profile.title`; a mapping without it
  gives `title is None`. The round trip `from_json(p.to_json())` therefore
  preserves both records and title.
- Derived profiles keep the title of the profile they are derived from:
  `copy()`, `filtered(min_duration=..., max_duration=...)` and
  `filter_profile_frame(profile, name)`.
- Merging does not keep a title: every result of `merge_profiles(left, right)`,
  `merge_profiles(iterable_of_profiles)` and
  `merge_profile_sequence(profiles)` has `title is None`, as does
  `profile_empty()`.
- `summary()` still returns exactly `sample_count`, `total_duration` and
  `distinct_stack_count`; the title is not part of it.

## Errors

`title` must be `None` or a non-empty `str`; anything else (`""`, `5`, `b"x"`,
`["x"]`) raises `ValueError` from `Profile(...)`, before any record is stored.
In a mapping or JSON text the `"title"` key, when present, must hold a non-empty
string (a present `"title": null` is invalid), and any other unknown key stays
invalid; `from_mapping`/`from_json` raise `ValueError` for these, as they do for
the other malformed inputs. Canonical sample validation is unchanged.

## Regression scope

Unchanged canonical behavior: sample validation, `Profile.copy` independence of
the record list, duration filters and their threshold errors, `stacks_containing`,
merge order and operand immutability, empty-iterable merges, trees, reports,
pruning, and mapping/JSON output for profiles without a title.
