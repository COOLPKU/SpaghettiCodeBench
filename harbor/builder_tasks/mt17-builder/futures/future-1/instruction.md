# Future 1 — a per-converter collection size limit

The canonical app ships the `convertlite` package: `Converter(strict=True|False)`
converts values into `int`, `float`, `str`, `bool`, `list[T]`, `set[T]`,
`tuple[T, ...]`, fixed tuples such as `tuple[int, str]`, `dict[K, V]` and
`Generator[T, None, None]` targets, with hooks, path-aware `ConversionError`s,
`unstructure` and `roundtrip`. This future adds exactly one behavior: an optional
upper bound on the number of items any collection node may carry.

## Required behavior

`Converter` accepts a new keyword-only constructor option `max_items`:

```python
Converter(*, strict=True, max_items=None)
```

- `max_items=None` (the default) means no limit: every existing conversion
  behaves exactly as before. The value is readable as `converter.max_items`.
- A non-negative `int` limit applies to **every collection node** that
  `structure` converts: `list[T]`, `set[T]`, `tuple[T, ...]`, fixed tuples,
  `dict[K, V]` and `Generator[T, None, None]`, at the root and at any nesting
  depth (list elements, dictionary values, tuple positions, generator elements).
- The size of a node is the number of **input** items it receives: the length of
  a list, tuple or set input, the number of entries of a dictionary, or the
  number of items an iterator or other finite iterable yields. Duplicates that a
  set target would collapse still count. Each node is counted on its own; the
  limit is not a total over the whole value. A node with exactly `max_items`
  items is accepted; `max_items=0` accepts only empty collections.
- A node over the limit raises `ConversionError` whose `path` is the path of that
  node (the caller-supplied `path` prefix plus the enclosing indices and keys,
  and no index of its own). The error is raised before any element of that node
  is converted: no hook is called for its elements and nothing is produced for it.
  The input kind of the node is still validated first, so a non-sequence input
  keeps its existing error.
- Iterator and iterable inputs are never drawn beyond `max_items + 1` items, so
  an over-limit iterator is rejected without being drained.
- For `Generator[T, None, None]` targets the limit is enforced when `structure`
  is called: an over-limit input raises from `structure` itself, not later
  during iteration. Element conversion of an accepted input stays lazy.
- Items within the limit convert exactly as before, including element, key and
  index paths of ordinary element failures.
- `roundtrip` applies the limit through `structure`; `unstructure` is not
  limited. The limit is a property of the instance: other converters and later
  calls are unaffected and the converter stays usable after a failure. Inputs are
  never mutated.

Boundary: a node whose item count equals the limit passes, one more fails;
an empty collection passes for every valid limit.

## Errors

No new exception type. `ConversionError` (a `ValueError`) reports an over-limit
node. A `max_items` that is not `None` or a non-negative `int` (for example `-1`
or `1.5`) raises `ValueError` when the converter is constructed.

## Regression scope

Unlimited converters, instance-level `strict` conversion of every supported
target, element/key/index error paths, hooks, generator laziness, iterator
single consumption, `unstructure` and `roundtrip`.
