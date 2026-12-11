# Round 5: Describe decorated languages from their docstring

Extend `language(...)` with keyword-only `description=None`. When it is None, use the first stripped line of the decorated callable docstring, or an empty string when there is no docstring. An explicitly supplied description always wins. Store the result on the registered descriptor.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A function documented "Parse docs files." yields descriptor.description == "Parse docs files."
- description="Given description" overrides the docstring.
- A function without a docstring yields description == ""

Errors and side effects:
- Docstring inspection never mutates the function and never fails on a missing __doc__.
- Registration failures still propagate unchanged.
