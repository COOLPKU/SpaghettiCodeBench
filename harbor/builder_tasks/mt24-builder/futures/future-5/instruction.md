# Give a registry a default case policy

The `langdesk` package in this repository is complete: it registers language descriptors, matches filenames with an optional per-call case policy, resolves workspace files to one language, lists, loads and classifies workspace files and caches their models. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

A `LanguageRegistry` gains a default case policy for filename matching.

- `LanguageRegistry(*, case_sensitive=None)` takes the default policy, and the registry exposes it as a read/write attribute `registry.case_sensitive` (`None` when not given). The policy is `None`, `True` or `False` with the round 12 meaning: host-native `fnmatch`, `fnmatchcase`, or casefolded `fnmatchcase`.
- The effective policy of every call that has a `case_sensitive` argument is the explicit value when it is not `None`, otherwise the registry default. An explicit `True` or `False` always overrides the registry default; an explicit `None` (or omitting the argument) means "use the registry default". This holds for `LanguageRegistry.candidates`, `LanguageRegistry.for_filename`, `Workspace.paths`, `Workspace.classify` (both for listing paths and for resolving each path's language) and, through them, `Workspace.load_all`.
- `Workspace.load(relative, ...)` has no case argument and resolves the file's language with the registry default. As in round 41 the language is resolved before the cache is consulted, so after the default changes such that the path no longer matches, `load` raises `RegistrationError`, the cached model stays in the cache untouched, and it is served again when the policy matches again.
- Assigning `registry.case_sensitive` changes the default for all later calls. It never changes registrations, descriptor order, names (language names stay case-insensitive) or cached models.
- `LanguageDescriptor.matches` is unchanged.

## Required public surface

- `LanguageRegistry(*, case_sensitive=None)` and `LanguageRegistry.case_sensitive` (readable and writable)
- Existing methods keep their signatures and semantics; a registry created without the option behaves exactly as before.

## Errors

- A value that is neither `None` nor a `bool` raises `TypeError` from the constructor and from assigning the attribute; a rejected assignment leaves the previous default in place.
- An invalid per-call `case_sensitive` still raises `TypeError` before any matching or directory walk, regardless of the registry default.
- Existing `RegistrationError` behavior (no match, ambiguity, preference mismatch) is unchanged under every policy.

## Regression scope

All canonical41 behavior is preserved: registration validation and order, priority and ambiguity resolution, per-call case options, batch registration, replace/unregister cache eviction, workspace listing, recursion option, loading, caching, revalidation before cache hits, invalidation, classification with preference and processor application.
