# Round 37: Serialize records to dictionaries

to_dict() returns plain, JSON-ready dictionaries of the model: the source name and one record per entity holding its name and attribute records with name/type/default/target. Work only inside the bounded fixed DSL described here; do not build a grammar generator or emulate the textX API.

Preserve all earlier published behavior. Implement this in the product namespace `entitydsl`. Use only the Python standard library; do not import the original upstream product.

Examples:
- entity record has keys ['attributes', 'name']; source_name == '<string>'
- input: 'entity P { name: text; }'

Errors and side effects:
- Malformed syntax raises ValueError with a message identifying the problem; type problems raise TypeError.
- Successful tokenization and parsing leave the input text unchanged and add no files.
