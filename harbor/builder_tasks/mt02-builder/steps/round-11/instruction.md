# Round 11: Identifier quoting escapes embedded double quotes

Add `quote_ident(name)` returning a double-quoted SQLite identifier with embedded `"` doubled. An empty or non-string name raises `CommandError` containing `non-empty`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- quote_ident("users") == '"users"'
- quote_ident('odd"name') == '"odd""name"'

Errors and side effects:
CommandError for empty or non-string identifiers.
