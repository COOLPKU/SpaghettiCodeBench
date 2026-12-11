# Round 31: Load a workspace file through its language parser

Add `load(relative)` reading the UTF-8 text of a workspace file, resolving its language with `for_filename` and returning `descriptor.parser(text)`. An unmatched file raises `RegistrationError`, a missing file raises `FileNotFoundError`, and a matching descriptor without a parser raises `RegistrationError`.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- note.txt containing "hello" with an upper parser -> "HELLO"
- load("note.md") raises RegistrationError when only "*.txt" is registered
- load("absent.txt") raises FileNotFoundError
- a "*.meta" descriptor without a parser raises RegistrationError

Errors and side effects:
- Resolution happens before reading, so unmatched files are never opened.
- The file is only read, never modified.
