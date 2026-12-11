# Round 40: Limit workspace listing to one directory level

Add keyword-only `recursive=True` to `Workspace.paths`. With `recursive=False` only direct children of the root are listed; nested matches are omitted. The existing case policy and sorting still apply.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- top.txt and nested/deep.txt: paths() -> ("nested/deep.txt", "top.txt")
- paths(recursive=False) -> ("top.txt",)
- directories themselves are never listed

Errors and side effects:
- Non-recursive listing never descends into subdirectories.
- No file contents are read either way.
