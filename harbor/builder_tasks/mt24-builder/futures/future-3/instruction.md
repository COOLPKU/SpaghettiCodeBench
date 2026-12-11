# Report per-file workspace load outcomes

The `langdesk` package in this repository is complete: it registers language descriptors, resolves workspace paths, loads them through caller-supplied parsers, caches workspace models, invalidates them, reports per-file language ownership and applies processor chains. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

`Workspace` gains `load_all_reporting_errors()`, a partial sweep over `self.paths()`:

- It returns a two-tuple `(models, errors)`.
- `models` maps every successfully loaded relative path to its model, using the same keys and models as `load_all()` would produce.
- `errors` maps each failing relative path to the exception instance raised while loading that path.
- A failure never aborts the sweep: later paths are still attempted.
- Paths are visited in the same sorted order as `paths()`, so both mappings are deterministic and their insertion order follows that sweep.
- Every path that `paths()` lists is either in `models` or in `errors`, never both, never neither.
- Successful loads populate the workspace cache exactly like `load()`; repeated calls do not re-run parsers for successful paths while failing paths are attempted again.

## Required public surface

- `Workspace.load_all_reporting_errors() -> tuple[dict[str, object], dict[str, Exception]]`
- Existing `Workspace` methods (`paths`, `load`, `load_all`, `invalidate`, `classify`) keep their signatures and semantics.

## Errors

- Every `Exception` raised while loading one path (parser exceptions, unreadable files, classification and ambiguity `RegistrationError`s, missing parsers) is recorded under that path's exact relative key and the sweep continues.
- `KeyboardInterrupt`/`SystemExit` are not swallowed.
- The method itself does not raise for per-file failures and does not cache failures.
- No new exception type is introduced; the collected objects are the original exception instances.

## Regression scope

All canonical41 behavior is preserved, including `load_all()` raising on the first failure, `load()` raising for its own path, path-boundary checks, cache identity for successful loads, invalidation, classification and processor application. Workspace listing and resolution rules remain unchanged.
