# Round 22: Replace several top-level fields immutably

Add `fieldwire.replace_fields(instance, **changes)` returning a `dataclasses.replace` copy with the named fields changed. Raise KeyError for a name that is not a model field and TypeError for a class or non-model. The original instance is unchanged and frozen models are supported.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `replace_fields(Entry(1), note='x') == Entry(1, 'x')` while the original remains `Entry(1)`.
- An unknown keyword raises KeyError; passing the class raises TypeError.

Errors and side effects:
Unknown names raise KeyError before construction; the source instance is never mutated.
