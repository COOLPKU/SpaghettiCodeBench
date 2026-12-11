# Future 3: Explain a setting's provenance chain

The completed product records, per setting, only the label of the layer that won
during resolution. Add one read-only query that reports the whole history:

`Config.explain(name)` returns a tuple of source labels, in application order,
from the earliest contributor to the winning one.

Observable contract:
- The sequence starts with `"default"` for every setting that the product
  defines, then lists each layer that supplied the key, in the existing
  resolution order. These include profile layers, `settings_files` entries
  (their path text), `"file"`, environment input through `from_env()` and
  `"explicit"`. Each contribution uses the label that the existing product
  records when that source wins, including its profile and environment labels.
- Only layers that actually supplied the setting appear. A default-only setting
  reports `("default",)`.
- Profiles created from a comma-separated profile name contribute one label per
  component whose `expand_profile()` mapping supplies the queried setting, in
  composition order. Repeated components each contribute, even if their values
  are equal. A profile that omits a setting contributes no label for that setting.
- `provenance[name]` still reports the winning label; `explain()` does not
  replace or reinterpret it.
- `Config.from_mapping()` starts at `("explicit",)`.
- `with_overrides(key=...)` appends one more `"explicit"` label for each
  overridden key and leaves the receiver's history unchanged.
- `explain()` results are immutable and independent copies; mutating the
  returned object is impossible.
- Unknown setting names raise `KeyError`.

Examples:
- `load_config(file_values={"line_length": 90}, explicit={"line_length": 100}).explain("line_length")`
  returns `("default", "file", "explicit")`.
- `load_config(settings_files=[first, second], explicit={"line_length": 83})`
  explains `line_length` as `("default", str(first), str(second), "explicit")`
  when both files supply `line_length`.
- `from_env(environ={"ISORT_LINE_LENGTH": "82"}, line_length=83)` records the
  environment contribution followed by `"explicit"`. Its environment label
  equals the winning label from `from_env(environ={"ISORT_LINE_LENGTH": "82"})`.

Regression scope: resolution precedence, validation, winning provenance labels,
immutability, `to_dict()`, `from_mapping()`, `with_overrides()`, `differences()`,
file loading, discovery, profiles and path selection stay unchanged.
