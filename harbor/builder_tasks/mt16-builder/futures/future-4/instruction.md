# Future 4: Lossless configuration snapshots

The completed product exports a resolved `Config` with `to_dict()` (a detached,
JSON-compatible dictionary of values) and builds one back with
`Config.from_mapping()`, which marks every key `"explicit"`. Provenance and
`config_file` are lost on that round trip. Add one lossless pair for tools that
persist or transmit a resolved configuration:

`Config.to_snapshot()` and `Config.from_snapshot(data)`.

Observable contract:
- `to_snapshot()` returns a new plain `dict` with exactly the keys `"values"`
  (equal to `to_dict()`), `"provenance"` (a plain dict mapping each setting to
  its source label) and `"config_file"` (a string or `None`). The result is
  JSON-serializable with `json.dumps` and is fully detached: mutating it,
  including nested lists, never changes the `Config`, and each call returns an
  independent object.
- `Config.from_snapshot(data)` returns a new read-only `Config` whose `values`,
  `provenance` and `config_file` equal the original's, also when `data` went
  through `json.dumps`/`json.loads` first. Provenance labels are kept verbatim
  (they are not reset to `"explicit"`), including `"default"`, file paths,
  profile labels and any `settings_files` labels.
- Restored values go through the same normalization as every other entry point,
  so tuple-valued settings (`skip`, `skip_glob`, `include_glob`) come back as
  tuples, `src_paths` as a tuple of `Path` objects, and `multi_line_output` as
  an integer; the restored configuration compares equal to the original with
  `differences()` returning `{}`, and its own `to_snapshot()` equals the
  snapshot it was built from.
- The restored configuration behaves like any resolved configuration:
  `with_overrides()` records `"explicit"` for the overridden keys only and keeps
  every other provenance label, and `values`/`provenance` cannot be mutated.
- Mutating `data` after `from_snapshot(data)` returns does not affect the result.
- Snapshots of configurations built by `load_config()`, `load_config_file()`,
  `discover_config()`, `from_env()`, `Config.from_mapping()` (which contains
  only the supplied keys) and `with_overrides()` all round-trip.

Errors:
- A non-mapping argument raises `TypeError`.
- Raise `ValueError` when the key set is not exactly
  `{"values", "provenance", "config_file"}`; when `values` or `provenance` is
  not a mapping; when the keys of `provenance` differ from the keys of
  `values`; when a provenance label is not a string; when `config_file` is
  neither a string nor `None`; and whenever the values are invalid under the
  published validation (unknown setting, `line_length` of `0`, a boolean
  `wrap_length`, ...).

Regression scope: `to_dict()`, `from_mapping()`, `with_overrides()`,
`differences()`, resolution precedence, validation, provenance labels,
immutability, file loading, discovery, profiles, environment parsing and path
selection stay unchanged.
