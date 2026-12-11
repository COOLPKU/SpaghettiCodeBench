# Round 16: Parse an empty entity body

A brace-delimited empty body is consumed and yields an entity with no attributes, so later declarations still parse. Work only inside the bounded fixed DSL described here; do not build a grammar generator or emulate the textX API.

Preserve all earlier published behavior. Implement this in the product namespace `entitydsl`. Use only the Python standard library; do not import the original upstream product.

Examples:
- names == ['P', 'Q'] and both attribute lists are empty
- input: 'entity P {} entity Q {}'

Errors and side effects:
- Malformed syntax raises ValueError with a message identifying the problem; type problems raise TypeError.
- Successful tokenization and parsing leave the input text unchanged and add no files.
