# Round 4: Follow symlinks that stay inside

Accept `symlinks='inside'`. In this mode a symlink component is allowed only when its resolved target is the data root or lies below it; an escaping symlink raises `RootEscapeError`. The default `'deny'` policy and its error remain unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A link to `inside/target.txt` resolves and its bytes are readable.
- A link whose target is outside the root raises `RootEscapeError`.

Errors and side effects:
Inside links are followed for this root only; escaping links are rejected before opening.
