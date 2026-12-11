# Round 35: Walk entities in declaration order

walk() yields entities in model order. Work only inside the bounded fixed DSL described here; do not build a grammar generator or emulate the textX API.

Preserve all earlier published behavior. Implement this in the product namespace `entitydsl`. Use only the Python standard library; do not import the original upstream product.

Examples:
- names == ['A', 'B']
- input: 'entity A {} entity B {}'

Errors and side effects:
- Malformed syntax raises ValueError with a message identifying the problem; type problems raise TypeError.
- Successful tokenization and parsing leave the input text unchanged and add no files.
