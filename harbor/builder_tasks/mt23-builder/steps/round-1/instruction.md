# Round 1: Tokenize identifiers

Recognize letter identifiers and expose them as tokens with kind 'IDENT'. Work only inside the bounded fixed DSL described here; do not build a grammar generator or emulate the textX API.

Preserve all earlier published behavior. Implement this in the product namespace `entitydsl`. Use only the Python standard library; do not import the original upstream product.

Examples:
- tokenize('entity Person') -> (Token('IDENT','entity'), Token('IDENT','Person'))
- input: 'entity Person'

Errors and side effects:
- Malformed syntax raises ValueError with a message identifying the problem; type problems raise TypeError.
- Successful tokenization and parsing leave the input text unchanged and add no files.
