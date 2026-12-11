# Round 22: Parse entities with attributes in declaration order

A model may contain multiple attributed entities, appended in source order. Work only inside the bounded fixed DSL described here; do not build a grammar generator or emulate the textX API.

Preserve all earlier published behavior. Implement this in the product namespace `entitydsl`. Use only the Python standard library; do not import the original upstream product.

Examples:
- names == ['A', 'B'] and attributes == [['a'], ['b']]
- input: 'entity A { a: text; } entity B { b: int; }'

Errors and side effects:
- Malformed syntax raises ValueError with a message identifying the problem; type problems raise TypeError.
- Successful tokenization and parsing leave the input text unchanged and add no files.
