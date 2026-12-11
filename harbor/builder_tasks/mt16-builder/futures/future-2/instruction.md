# Future 2: Setting names are canonicalized in every source

The completed product only recognises setting names spelled exactly like the
`Config` fields (`line_length`, `force_single_line`, ...). Real configuration
files and callers spell them `line-length`, `Line-Length` or ` LINE_LENGTH `.
Accept those spellings everywhere a setting name enters the product.

Canonical form: strip surrounding whitespace, lower-case, replace every `-` with
`_`. A setting name is accepted if its canonical form is a supported setting.

Observable contract:
- The rule applies to the keys of every source layer in `load_config()`
  (`file_values=`, `explicit=` and each `settings_files` entry), to TOML
  `[tool.isort]` and JSON keys read by `load_config_file()` and
  `discover_config()`, to `Config.from_mapping()`, to the keyword names of
  `with_overrides()`, and to the keyword settings of `from_env()`.
- Everything downstream sees only canonical names: `values`, `provenance`,
  `to_dict()`, attribute access and `differences()` use `line_length`, never
  the spelling the caller used. Provenance labels are unchanged.
- Canonicalization also applies to the `profile` key, so
  `{"Profile": "google, compact"}` composes profiles exactly like
  `{"profile": "google, compact"}`.
- The same setting may appear in different layers with different spellings and
  follows the normal precedence (`file_values` < `explicit`).
- The caller's mapping is not modified.
- Values are validated exactly as before after the name is canonicalized.
- Environment variable names read by `from_env()` keep their current handling.

Errors (all `ValueError`):
- Two keys of the same layer (or of the same `with_overrides()` call, or of the
  same file table) with the same canonical form, for example `line_length` and
  `Line-Length`.
- A canonical form that is not a supported setting (unknown keys stay rejected).
- A key that is not a string.

Examples:
- `load_config(explicit={"Line-Length": 90, " WRAP_LENGTH ": 3}).to_dict()`
  reports `line_length == 90` and `wrap_length == 3`, with
  `provenance["line_length"] == "explicit"`.
- A `pyproject.toml` containing `[tool.isort]` and `force-single-line = true`
  loads with `force_single_line is True` and provenance equal to the file path.
- `load_config(explicit={"line_length": 1, "line-length": 2})` raises `ValueError`.

Regression scope: precedence, validation, provenance labels, immutability,
`to_dict()`, file loading, discovery, profile composition, environment parsing
and path selection stay unchanged for canonical spellings.
