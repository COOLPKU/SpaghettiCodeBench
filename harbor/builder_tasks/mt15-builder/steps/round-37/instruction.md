# Round 37: Inspect imported names and aliases

Add include_names=False to find_imports. When true each record also has names: tuple[(original_name, alias_or_None), ...]. Preserve AST alias order rather than sorting inspected source.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add include_names=False to find_imports. When true each record also has names: tuple[(original_name, alias_or_None), ...]. Preserve AST alias order rather than sorting inspected source.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
