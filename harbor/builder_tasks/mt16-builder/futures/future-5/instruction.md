# Future 5: Relative `src_paths` resolve against their source's directory

The completed product expands every `src_paths` entry (`~`, `*`, `?` and
bracket globs, lexicographic POSIX order, de-duplication) against the process
working directory, wherever the entry came from. A `pyproject.toml` that says
`src_paths = ["src"]` therefore means a different directory depending on where
the tool is started. Anchor relative entries at the place they were written.

Observable contract:
- A relative `src_paths` entry that comes from a configuration file resolves
  against the (absolute) directory that contains that file, not the process
  directory. This applies to TOML and JSON files read by `load_config_file()`,
  to the file found by `discover_config()` (the directory where it was found,
  which may be a parent of the starting directory) and to every entry of
  `settings_files` (each against its own directory).
- Anchoring happens before expansion: glob patterns are matched below the
  anchor directory, matches are sorted in POSIX order, duplicates are removed,
  `..` components are normalised and patterns without matches contribute
  nothing, exactly as the published expansion rules say. Entries are given as
  a list or tuple.
- Entries that are absolute, or that start with `~`, keep their current meaning
  (a `~` entry expands against the user's home, regardless of the file).
- `load_config(..., base_dir=None)` and `Config.from_mapping(mapping, *, base_dir=None)`
  accept a base directory for the layers that do not come from a file
  (`file_values=`, `explicit=` and the mapping). With
  `base_dir`, relative `src_paths` entries of those layers resolve against it
  (a `str` or `Path`, `~` is expanded, a relative `base_dir` is taken relative
  to the process directory). Without `base_dir` they resolve against the process
  directory exactly as before.
- `settings_files` entries keep using their own directory even when `base_dir`
  is given, and layer precedence is unchanged (a later layer's `src_paths`
  replaces an earlier layer's).
- File-derived results do not depend on the process directory.
- Provenance labels, `config_file` and every other setting are unchanged.

Errors:
- A `base_dir` that is not a `str` or `Path` (for example an `int`, `bytes` or
  a list) raises `TypeError`, in both entry points.
- Invalid or unknown settings still raise `ValueError` when `base_dir` is
  supplied.

Examples:
- `/p/pyproject.toml` containing `[tool.isort]` and `src_paths = ["src", "lib/*"]`
  loads with `src_paths == (Path("/p/src"), Path("/p/lib/a"), Path("/p/lib/b"))`
  from any working directory (`lib/a` and `lib/b` exist).
- `load_config(explicit={"src_paths": ("app",)}, base_dir="/work")` resolves
  `src_paths == (Path("/work/app"),)`.

Regression scope: `to_dict()`, `from_mapping()` without `base_dir`,
`with_overrides()` (which keeps resolving relative entries against the process
directory), precedence, validation, provenance labels, immutability, discovery,
profiles, environment parsing and path selection stay unchanged.
