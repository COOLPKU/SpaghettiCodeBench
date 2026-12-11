# Future 5 — every ConversionError names the node it failed on

The canonical app ships the `convertlite` package: `Converter(strict=True|False)`
converts values into `int`, `float`, `str`, `bool`, `list[T]`, `set[T]`,
`tuple[T, ...]`, fixed tuples such as `tuple[int, str]`, `dict[K, V]` and
`Generator[T, None, None]` targets, with hooks, `unstructure` and `roundtrip`.
A failing conversion raises `ConversionError(message, path)`, a `ValueError`
whose `path` locates the failing node and whose message ends with the
` @ $['row'][2]`-style suffix. This future adds exactly one behavior: the error
also says **what** was being converted at that node.

## Required behavior

Every `ConversionError` raised by `Converter.structure` (and therefore by
`roundtrip`, and by consuming a lazy `Generator` result) gains two
attributes:

- `error.value` — the very object that was passed for the failing node
  (`error.value is item` holds);
- `error.target` — the annotation of the failing node (`error.target == int`,
  `list[int]`, `tuple[int, str]`, ...).

The failing node is the innermost node whose conversion failed, the same node
that `error.path` locates:

- scalar mismatch, lenient constructor failure and lossy integer conversion:
  the scalar value and its scalar target (for `list[int]` input `[1, 'x']` the
  error at path `(1,)` has `value == 'x'` and `target is int`);
- a registered structure hook that raises: the raw value given to the hook and
  the annotation it is registered for;
- wrong input kind for a collection (for example a number or a dict for a list
  target, a non-dict for a `dict` target, a non-iterable for a sequence or
  `Generator` target), a fixed tuple of the wrong length and a set whose
  converted elements are unhashable: the collection input exactly as passed for
  that node and the collection annotation;
- a failing dictionary key or value: the raw key (or raw value) and the key (or
  value) annotation, with the paths already published for keys and values;
- an element that fails when a lazy `Generator` result is consumed: the raw
  element and the element annotation;
- an unsupported annotation: the value and that annotation.

Values and targets are reported at every nesting depth and under a caller
`path` prefix; the prefix does not change them.

Boundary: when an inner node fails, the outer collection nodes it sits in are
not reported; `error.value` and `error.target` always describe the innermost
failing node, never the root input.

## Errors

No new exception type, no change to messages, `path` or the suffix format. The
attributes are metadata only: raising behavior, error types, element ordering
and hook calls are exactly as before.

## Regression scope

`ConversionError.path` and message suffix for every supported target, strict
and lenient policy, hook dispatch and hook failure wrapping, tuple arity,
dictionary key/value paths, set deduplication and unhashable items, generator
laziness and iterator single consumption, `unstructure` and `roundtrip`.
