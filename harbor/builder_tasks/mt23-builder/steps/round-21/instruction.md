# Round 21: Parse multiple attributes in declaration order

Multiple attribute records are accepted and appended in source order. Work only inside the bounded fixed DSL described here; do not build a grammar generator or emulate the textX API.

Preserve all earlier published behavior. Implement this in the product namespace `entitydsl`. Use only the Python standard library; do not import the original upstream product.

Examples:
- names == ['a', 'active'] and second default is False
- input: 'entity P { a: text; active: bool = false; }'

Errors and side effects:
- Malformed syntax raises ValueError with a message identifying the problem; type problems raise TypeError.
- Successful tokenization and parsing leave the input text unchanged and add no files.
