# Give languages alternate names

The `langdesk` package in this repository is complete: it registers language descriptors in order, resolves filenames to one language, builds and caches models per language, and loads and classifies workspace files. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

`LanguageDescriptor` gains a keyword-only `aliases=None` parameter and an `aliases` attribute. Aliases are alternate names for the same language, and every place that identifies a language by name must accept them.

- `aliases` is normalized like `patterns`: `None` becomes `()`, a single string becomes a one-element tuple, any other iterable becomes a tuple that keeps its order and the exact spelling of each entry. `LanguageDescriptor("x", "*.x").aliases` is `()`. A non-iterable value raises `TypeError`, as for `patterns`.
- The names and aliases of all registered languages form one case-insensitive namespace. `find(x)` returns the descriptor whose name **or** alias equals `x` case-insensitively; it still returns `None` for a non-string.
- Everything that takes a language name takes an alias with identical results: `build(x, text)` (an alias and the real name share one cache, so the same object is returned and the parser runs once), `clear_cache(x)` (evicts and counts that language's models), `unregister(x)` (removes the whole language and returns its descriptor; both its name and its aliases become free again and its cached models are evicted), `for_filename(filename, preferred=x)`, `Workspace.load(path, preferred=x)` and `Workspace.classify(preferred=x)`. `classify` still reports the descriptor's own `name`, never the alias.
- `register`, `register_all` and `replace` validate every alias after the existing name, pattern and priority checks: each alias must be a non-blank string. A descriptor's name and aliases must also be distinct from each other case-insensitively.
- No name or alias may be claimed twice. `register` and `register_all` reject a descriptor if its name or any alias equals, case-insensitively, any name or alias of an already registered language; `register_all` applies the same rule between descriptors of the same batch. `replace` keeps targeting the language whose *name* equals the new descriptor's name, replaces it in place (same position, cache evicted for that language, the old aliases are released and the new ones take effect) and rejects names or aliases that collide with any *other* language; a replacement may reuse the aliases of the language it replaces.

## Required public surface

- `LanguageDescriptor(name, patterns, parser=None, *, priority=0, description="", aliases=None)` and `LanguageDescriptor.aliases`
- Existing `LanguageRegistry` and `Workspace` methods keep their signatures and semantics.

## Errors

- A blank or non-string alias, a repeated name/alias inside one descriptor, and any collision described above raise `RegistrationError`; no new exception type is introduced.
- A rejected `register`, `register_all` or `replace` changes nothing: registrations, order, identity and cached models stay as they were, and a rejected batch registers none of its descriptors.
- An alias that is not registered behaves exactly like any unknown name (`find` returns `None`, `build` raises `RegistrationError`, `unregister` returns `None`, `clear_cache` returns `0`, a `preferred` that does not match raises `RegistrationError`).

## Regression scope

All canonical41 behavior is preserved for descriptors without aliases: duplicate-name rejection, validation order, atomic batches, replace/unregister cache eviction, priority and ambiguity resolution, case options, workspace listing, loading, caching and processor application.
