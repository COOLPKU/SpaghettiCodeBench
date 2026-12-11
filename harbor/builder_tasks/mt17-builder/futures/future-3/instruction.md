# Future 3 — report every conversion failure instead of only the first

The canonical app ships the `convertlite` package: `Converter(strict=True|False)`
converts values into `int`, `float`, `str`, `bool`, `list[T]`, `set[T]`,
`tuple[T, ...]`, fixed tuples such as `tuple[int, str]`, `dict[K, V]` and
`Generator[T, None, None]` targets, with hooks, path-aware `ConversionError`s,
`unstructure` and `roundtrip`. `structure` stops at the first failure and raises
one `ConversionError`. This future adds exactly one behavior: a diagnostic call
that reports every independent failure of one conversion.

## Required behavior

```python
Converter.collect_errors(value, target, *, path=()) -> list[ConversionError]
```

- It performs the same conversion as `structure(value, target, path=path)` under
  the instance policy and hooks, but **never raises `ConversionError`**: it
  returns the list of failures. An empty list means `structure` with the same
  arguments succeeds.
- Each returned item is a `ConversionError` with the `path` that `structure`
  would report for that failing node: the caller-supplied prefix, the enclosing
  list/tuple/generator indices and dictionary keys (a failing key reports the
  raw input key, a failing value reports the converted key).
- Errors appear in traversal order: input order of elements, and for a
  dictionary entry its key before its value. Elements after a failing element are
  still converted, so one call can return several errors. For targets without
  `Generator` the error that `structure` raises is always the first item of the
  list and has the same `path`; for targets with `Generator` nodes, whose
  elements `structure` only converts when consumed, every error `structure`
  or its consumed result raises is one of the listed errors.
- A node that is itself invalid contributes exactly one error and its children
  are not examined: wrong input kind (for example a dict given to a list target,
  a non-dict for a dict target, a non-iterable for a sequence target), a fixed
  tuple of the wrong length, a hook failure (a registered hook raising
  is one error at the node, with the original exception as `__cause__`), and a
  set whose converted elements are unhashable. A set node with failing elements
  reports only those element errors.
- A dictionary entry whose key fails reports that one error and its value is not
  examined. An entry whose key converts is still examined for value failures.
- `Generator[T, None, None]` targets are consumed inside the call: every element
  is converted and its failures are reported; an iterator input is drawn exactly
  once.
- Hooks follow the same rules as in `structure`: a hook is called once for each
  node it owns that is reached, its result is not re-validated, and no hook runs
  for a node whose parent was rejected. Hook results are not returned.
- `collect_errors` does not mutate its input, does not change the converter, may
  be called repeatedly with identical results, and leaves later `structure`
  calls unaffected, including after a call that reported errors.

Boundary: a valid value returns `[]`; for a scalar target, `collect_errors`
returns a one-item list for a mismatch and `[]` otherwise.

## Errors

`collect_errors` raises no new exception type and no `ConversionError`; only the
errors of the conversion are returned. `structure`, `unstructure` and
`roundtrip` keep raising at the first failure exactly as before.

## Regression scope

`structure` first-failure behavior and error paths for every supported target,
lenient and strict policy, hooks and hook failures, fixed-tuple arity, dict key
and value paths, set deduplication and unhashable items, generator laziness and
iterator single consumption, `unstructure` and `roundtrip`.
