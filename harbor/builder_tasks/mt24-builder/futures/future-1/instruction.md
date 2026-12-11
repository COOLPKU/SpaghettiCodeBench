# Freeze registries against changes

The `langdesk` package in this repository is complete: it registers language descriptors and model processors, resolves and classifies workspace files, caches built models and applies processor chains. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

`LanguageRegistry` and `ProcessorRegistry` each gain a freeze switch:

- `freeze()` puts the registry into a frozen state; `unfreeze()` leaves it. Both return `None` and are idempotent. A new registry is not frozen.
- `frozen` is a read-only boolean property reporting the current state of that one registry. Freezing one registry never freezes another registry, a workspace or a cache.
- While a registry is frozen, every call that registers, removes or replaces entries raises `RegistrationError` and leaves the registry (and, for a language registry, its model cache) exactly as it was. These calls are `register`, `register_all`, `unregister` and `replace` on both registries, and the module-level `language(registry, name, patterns, ...)` decorator on a frozen `LanguageRegistry` (the function stays unregistered).
- The frozen check comes first. A frozen registry rejects *every* such call, including calls that would otherwise have been a successful no-op or a plain `None` result: `register_all([])`, `unregister` of a name that is not registered, `replace` of an unknown name, and arguments that would otherwise fail validation.
- Everything that only reads or evaluates stays available while frozen: `find`, `descriptors`, `len`, `candidates`, `for_filename`, `ordered`, `apply`, `build` (a cache hit returns the cached object, a miss builds and caches), `clear_cache`, and all `Workspace` operations (`paths`, `load`, `load_all`, `classify`, `invalidate`) over frozen registries.
- After `unfreeze()` all mutating calls behave exactly as before.

## Required public surface

- `LanguageRegistry.freeze()`, `LanguageRegistry.unfreeze()`, `LanguageRegistry.frozen`
- `ProcessorRegistry.freeze()`, `ProcessorRegistry.unfreeze()`, `ProcessorRegistry.frozen`
- Existing methods keep their signatures and semantics.

## Errors

- A rejected call while frozen raises `RegistrationError`; no new exception type is introduced.
- A rejected call changes nothing: registrations, their order and identity, cached models and cache eviction counts stay as they were, and processors are never invoked.

## Regression scope

All canonical41 behavior is preserved while a registry is not frozen: validation order, duplicate rejection, atomic batches, replace/unregister cache eviction, priority and ambiguity resolution, case options, workspace loading, caching and processor chains.
