# Future 4 — unstructure hooks that apply everywhere plain values are produced

The canonical app ships the `convertlite` package: `Converter` converts values
into `int`, `float`, `str`, `bool`, `list[T]`, `set[T]`, `tuple[...]`,
`dict[K, V]` and `Generator[T, None, None]` targets, with structure hooks,
path-aware `ConversionError`s, `unstructure(value)` (lists, tuples, sets and
finite iterators become plain lists, dictionaries stay dictionaries with
recursively unstructured keys and values, scalars pass through) and
`roundtrip(value, target)` (structure, then unstructure). This future adds
exactly one behavior: caller-supplied hooks for the reverse direction.

## Required behavior

```python
Converter.register_unstructure_hook(type_, hook)   # returns the same Converter
Converter.unstructure(value, *, path=())
```

- `register_unstructure_hook(type_, hook)` registers `hook` for the Python class
  `type_` (for example `int`, `str`, `bool`, `float`, `list`, `tuple`, `set`,
  `dict`). It returns the same converter so calls can be chained, and
  registrations belong to the instance. Re-registering a class replaces its hook.
  Structure hooks and unstructure hooks are independent registries.
- Dispatch is by the **exact** class of a value, `type(value) is type_`:
  a hook for `int` is not called for `True` or `False` (they are `bool`) nor
  for an `int` subclass instance; a hook for `bool` is called for booleans only.
- Every node that `unstructure` visits is a candidate: the root value, the items
  of a list, tuple, set or finite iterator, and both the keys and the values of
  a dictionary, at any depth. When the node's class has a hook, the hook is
  called exactly once as `hook(value)` and its return value becomes the
  unstructured node **as is**: it is not unstructured again, no hook is applied
  to it again, and the children of the node are not visited. A container hook
  therefore owns its whole subtree.
- Nodes without a hook keep the published unstructure behavior.
- `roundtrip(value, target)` applies the registered unstructure hooks to the
  structured value, so a hook registered for `int` is visible in the plain result
  of `roundtrip([1, 2], list[int])` and of nested dictionary and set
  annotations. Structure hooks still apply on the way in.
- `path` is the caller prefix for error reports; it does not change the result.
- Inputs are not mutated. Hooks are called in input order; a dictionary entry's
  key hook runs before its value hook.

Boundary: a value whose class has no hook (including `None`) and any `int`
subclass instance is passed through unchanged by a hook for `int`.

## Errors

If a hook raises, `unstructure` (and `roundtrip`) raises `ConversionError`
chained from the original exception (`__cause__` is the hook's exception)
instead of letting it escape. Its `path` is the caller prefix followed by the
position of the node whose hook failed: list/tuple/set/iterator items by index
in iteration order, dictionary entries by the key as it appears in the input
(for a failing key hook and for a failing value hook alike), and `()` plus the
prefix for the root. `str(error)` keeps the canonical ` @ $['a'][1]` suffix
format. The converter stays usable after a failure.

## Regression scope

`unstructure` of lists, tuples, sets, iterators and mappings without hooks,
`roundtrip` of list, nested dictionary and set annotations, structure
hooks and their failure wrapping, per-instance registries, bool/int exactness,
and `structure` with every supported target.
