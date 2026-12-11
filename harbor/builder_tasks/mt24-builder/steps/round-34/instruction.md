# Round 34: Load every workspace model at once

Add `load_all()` returning a dict from each path returned by `paths()` to its loaded model, inserted in sorted path order. It must reuse the per-path cache and return the same objects a single `load` would.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a.txt "ay" and b.txt "bee" with an upper parser -> {"a.txt": "AY", "b.txt": "BEE"}
- list(models) -> ["a.txt", "b.txt"]
- skip.md is not in the mapping

Errors and side effects:
- A parse failure propagates and leaves earlier cached models in place.
- No extra parse happens for paths already cached.
