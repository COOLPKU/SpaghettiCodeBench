# Round 38: Control case matching while listing workspace files

Add keyword-only `case_sensitive=None` to `Workspace.paths`, forwarded to `LanguageRegistry.candidates`. `None` keeps host-native matching, `True` forces `fnmatchcase`, and `False` casefolds both sides; a value that is neither None nor bool raises `TypeError`.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- file upper.TXT with pattern "*.txt": paths() -> (), paths(case_sensitive=False) -> ("upper.TXT",)
- paths(case_sensitive=True) -> ()
- paths(case_sensitive="no") raises TypeError

Errors and side effects:
- Invalid policy values raise before walking the directory.
- File contents are never read by paths.
