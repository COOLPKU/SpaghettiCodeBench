# Round 35: Keep workspace loads inside the root

Reject paths that leave the workspace root: a non-string path, an absolute path or a path containing ".." traversal raises `ValueError` before resolving a language, reading a file or calling a parser.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- load("../outside.txt") raises ValueError and the parser is never called
- load(str(outside_absolute_path)) raises ValueError
- load(None) raises ValueError
- a normal relative path still loads

Errors and side effects:
- Boundary validation happens first, so no file outside the root is read.
- Failed boundary checks cache nothing.
