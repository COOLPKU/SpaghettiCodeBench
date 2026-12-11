# Round 30: List workspace files that match a language

Add `Workspace(root, registry)` and `paths()` returning a tuple of POSIX relative paths for every file under the local root whose relative path matches any registered language, sorted, recursively. Unmatched files are skipped and no model is parsed.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a.txt and models/b.txt with "*.txt" -> ("a.txt", "models/b.txt")
- c.md is skipped
- an empty registry yields () even when files exist

Errors and side effects:
- paths never reads file contents and never mutates the registry.
- Result paths are POSIX style and sorted lexicographically.
