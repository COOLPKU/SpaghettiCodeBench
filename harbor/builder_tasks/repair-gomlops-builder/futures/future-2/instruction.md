# Future 2 — One identifier rule for models, experiments, and keys

The model registry (rounds 1–18, 41) and the experiment tracker (rounds 19–40) are
complete. Both accept any string as an identifier today: an empty model name, an
experiment named `"\n"`, a metric key with a trailing space, a tag key with a
control character all register and persist.

Add exactly one capability: a single *valid name* rule that every identifier entry
point enforces.

## Rule

A name is valid if and only if all of the following hold:

- it is not empty;
- it has no leading or trailing white space (Unicode white space, as
  `strings.TrimSpace` defines it);
- it contains no control character (any rune below U+0020, or U+007F).

Internal spaces and any other characters (for example non-ASCII letters, `:`, `,`,
`.`, `-`, `_`) are valid.

## Where the rule applies

| Package | Entry point | Names checked |
|---|---|---|
| `registry` | `RegisterModel` | the model `name` |
| `registry` | `CreateVersion` | every key of `metrics` |
| `registry` | `UpdateVersionMetrics` | every key of `patch` |
| `experiment` | `CreateExperiment` | the experiment `name` |
| `experiment` | `LogRunPayload` | every key of `parameters`, `metrics`, and `tags` |
| `experiment` | `UpdateRunParameters` | every key of `patch` |
| `experiment` | `ReplaceRunTags` | every key of `tags` |

Only these names are restricted. Frameworks, descriptions, model tags, version tag
strings, model-config keys and values, and run tag *values* remain free-form.
Lookups (`GetModel`, `GetExperiment`, ...) keep returning their published
not-found errors for names that are absent, valid or not.

## Contract

- A call that contains any invalid name returns an error and changes nothing: no
  in-memory state, no files in the data directory, no consumed version number
  (`CreateVersion`), and no consumed global run identifier (`LogRunPayload`). A
  patch or map with one invalid key among valid ones is rejected as a whole.
- Valid names behave exactly as before and survive reopening the registry or
  tracker on the same directory.
- Every previously published error and ordering contract at these entry points is
  unchanged: duplicates, unknown models/experiments/versions/runs, non-finite patch
  values in `UpdateVersionMetrics` and `UpdateRunParameters`, the nil-patch no-op of
  `UpdateRunParameters`, nil `ReplaceRunTags` clearing the tags, detached returns.

## Regression scope

All behavior for valid names, all other registry and tracker operations, queries,
aggregation, exports, and persistence must remain unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It is table-driven over
every entry point above and over invalid and valid spellings. It checks rejection
without file, state, version-number, or run-ID side effects; acceptance and
persistence of valid names after reopen; and the published error behavior of the
same calls.
