# Future 2 — collection-target hooks and their failure path

The canonical app ships `Converter.register_structure_hook(target, hook)`, which
replaces scalar conversion for `int`, `float`, `str` and `bool` targets, and
`ConversionError(message, path)` which reports the failing node as
`path` plus a ` @ $['row'][2]`-style suffix. This future adds exactly one
behavior: the same hook mechanism for collection annotations, with the caller's
path preserved when such a hook fails.

## Required behavior

- `register_structure_hook` accepts any annotation the converter can convert,
  including `list[T]`, `set[T]`, `tuple[...]`, `dict[K, V]` and
  `Generator[T, None, None]`. Registrations stay per instance.
- When a node is converted and its target annotation is registered, the hook is
  called once as `hook(value, target)` with the raw value and the annotation,
  and its return value becomes the converted node. The built-in conversion of
  that node is skipped entirely, including element conversion and validation,
  so the hook owns the whole subtree.
- Dispatch uses exact annotation identity as the registry key: a hook for
  `list[int]` fires for every `list[int]` node (root or nested) and never for a
  `list[list[int]]` or a `list[str]` node.
- Scalar hooks keep their canonical semantics and element paths; a collection
  hook and a scalar hook on the same converter do not shadow one another.
- If a collection hook raises, `structure` raises `ConversionError` whose
  `path` is exactly the path of the node being converted: the caller-supplied
  `path` for a root node (no element index is invented), or the path built from
  enclosing indices and converted dict keys for a nested node. The message
  contains the hook's error text and the canonical `@ $...` path suffix.

Boundary: a failing root hook called with `path=('row',)` reports
`error.path == ('row',)` and a message ending in ` @ $['row']`; without a caller
path it reports `()` and ` @ $`.

## Errors

Collection-hook failures never escape as the hook's own exception type: any
exception raised by a collection hook becomes a `ConversionError` pinned to the
converted node's path. Scalar-hook failures and built-in conversion failures
keep their existing `ConversionError` behavior.

## Regression scope

Scalar hook dispatch and its gating at depth and under mappings, hook failure
paths for elements (`('row', 0)`, `('k',)`), per-instance hook isolation, and
all hook-free conversions of every supported target.
