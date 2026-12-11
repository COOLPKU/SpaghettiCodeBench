# Future 1: `None` means "this source did not supply the setting"

The completed product resolves a `Config` from file values, `settings_files`,
explicit values and profile layers, and the same settings also enter through
`Config.from_mapping()`, `with_overrides()`, `from_env()` keyword settings,
`load_config_file()` and `discover_config()`. Today a `None` value is simply an
invalid value (for example `explicit={"line_length": None}` raises
`ValueError`). Make `None` uniformly mean "this source did not supply this
setting", at every one of those entry points.

Observable contract:
- A key whose value is `None` in any source layer (`file_values=`, `explicit=`
  and any `settings_files` entry, including a JSON `null` read by
  `load_config_file()`, `discover_config()` or `settings_files`) behaves exactly
  as if the key were absent from that layer: the value and the provenance label
  contributed by lower layers are kept, and a setting that no layer supplied
  keeps the default value with provenance `"default"`.
- A `None` in a higher layer therefore never hides a lower layer's value, and it
  does not change which profile composition applies: a `None` `profile` does not
  replace a `profile` supplied by a lower layer. A `null` in a later
  `settings_files` entry does not erase what an earlier entry supplied.
- Only `None` is unset. Falsy real values (`0`, `False`, `()`) are normal values
  and still override lower layers, with the overriding layer's label.
- `Config.from_mapping(mapping)` treats `None` keys as absent from the input
  mapping. Its values and provenance equal those obtained after removing those
  keys, including any defaults the existing implementation supplies. Other
  supplied keys are marked `"explicit"` as before.
- `config.with_overrides(key=None)` leaves that setting's value and provenance
  exactly as they were; other keywords apply as before; the receiver is never
  mutated and a new `Config` is still returned.
- `from_env(...)` keyword settings that are `None` do not override the
  environment-derived value or the default.
- A `None` never excuses an invalid or unknown entry: a `None`-valued key that
  is not a supported setting raises `ValueError` at every entry point, and
  invalid non-`None` values elsewhere in the same layer still raise
  `ValueError`.

Examples:
- `load_config(file_values={"line_length": 90, "wrap_length": 4}, explicit={"line_length": None, "wrap_length": 3})`
  resolves `line_length == 90` labelled `"file"` and `wrap_length == 3`
  labelled `"explicit"`.
- `Config.from_mapping({"line_length": None, "wrap_length": 3}).to_dict()`
  equals `Config.from_mapping({"wrap_length": 3}).to_dict()`.
- `load_config(file_values={"profile": "google, compact"}, explicit={"profile": None})`
  has the same values and provenance as
  `load_config(file_values={"profile": "google, compact"})`, preserving the
  existing expansion behavior of that source.
- `load_config(explicit={"profile": "google, compact", "wrap_length": None})`
  still composes the explicit profiles (`line_length == 88`).
- `load_config(explicit={"nope": None})` raises `ValueError`.

Regression scope: resolution precedence, validation, provenance labels,
immutability, `to_dict()`, `differences()`, file loading, discovery, profile
composition, environment parsing and path selection stay unchanged for every
input that contains no `None`.
