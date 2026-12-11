# Round 26: Choices after conversion

Add choices after conversion for both getters: a disallowed scalar returns default unless required, when it raises BadRequest. Optional lists omit disallowed items; a required list rejects any disallowed item. Empty choices reject every supplied value.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- type=int with choices=(2, 3) filters a list to [2, 3]
- a scalar outside choices returns the default

Errors and side effects:
Choices are compared with converted values and never mutated.
