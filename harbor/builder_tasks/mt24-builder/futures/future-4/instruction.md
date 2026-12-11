# Exclude workspace paths with ignore patterns

The `langdesk` package in this repository is complete: it registers language descriptors, resolves workspace paths, loads them through caller-supplied parsers, caches workspace models, reports per-file language ownership and applies processor chains. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

`Workspace(root, registry, processors=None, *, ignore=None)` gains a keyword-only `ignore` option, a set of exclusion patterns fixed for the lifetime of the workspace.

- `ignore` may be `None` (nothing is excluded), a single string, or an iterable of strings; it is normalized to a tuple that keeps order. Anything that is not one of these raises `RegistrationError` from the constructor, as does an iterable with a non-string or blank entry.
- A path is *ignored* when its POSIX path relative to the workspace root matches any ignore pattern using `fnmatch.fnmatchcase` (so the match is case-sensitive, `*` also spans `/`, and `"build/*"` excludes everything below `build/`). Ignored paths behave as if they did not exist for the workspace, whatever languages are registered and whatever case option is used:
  - `paths()` never lists them, for every `case_sensitive` and `recursive` setting.
  - `load_all()` and `classify(...)` therefore never include them. `classify` never resolves a language for them, so a path that would be ambiguous or have a failing preference is not an error while it is ignored.
  - `load(relative, ...)` of an ignored path raises `RegistrationError` before a language is resolved, the file is read or any parser or processor runs, and caches nothing. `load` still rejects non-string, absolute and `..` paths with `ValueError` first, even if they would also match an ignore pattern.
- Paths that are not ignored behave exactly as before; the ignore patterns never change which languages match a filename and never touch the registry, the cache or file contents.

## Required public surface

- `Workspace(root, registry, processors=None, *, ignore=None)`
- Existing `Workspace` methods (`paths`, `load`, `invalidate`, `load_all`, `classify`) keep their signatures and semantics.

## Errors

- Invalid `ignore` values raise `RegistrationError`; no new exception type is introduced.
- Loading an ignored path raises `RegistrationError`; a missing, unmatched or parserless path keeps its existing error.

## Regression scope

All canonical41 behavior is preserved for workspaces created without `ignore`: listing, sorting, case and recursion options, loading, cache identity, revalidation of languages before cached models, invalidation, classification with preference and processor application.
