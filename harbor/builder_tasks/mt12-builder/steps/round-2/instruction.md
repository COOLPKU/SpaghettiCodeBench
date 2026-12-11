# Round 2: Accept dataclass instances during introspection

Extend `fields` so a dataclass instance is accepted and inspected through its class, while dataclass classes keep working and non-dataclass inputs still raise TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `Entry(3)`, `[f.name for f in fields(Entry(3))] == ['value']`.
- `fields(3)` raises TypeError.

Errors and side effects:
Non-dataclass classes and ordinary values raise TypeError; no mutation occurs.
