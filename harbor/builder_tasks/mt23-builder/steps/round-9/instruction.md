# Round 9: Decode escaped quotes in strings

Interpret a backslash-escaped quote inside a string literal. Work only inside the bounded fixed DSL described here; do not build a grammar generator or emulate the textX API.

Preserve all earlier published behavior. Implement this in the product namespace `entitydsl`. Use only the Python standard library; do not import the original upstream product.

Examples:
- the STRING token value is 'a"b'
- input: 'entity P { name: text = "a\\"b"; }'

Errors and side effects:
- Malformed syntax raises ValueError with a message identifying the problem; type problems raise TypeError.
- Successful tokenization and parsing leave the input text unchanged and add no files.
