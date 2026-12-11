# Round 35: Decide when gzip applies

`should_gzip` is true only when the payload reaches the threshold and gzip is the chosen coding.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 4 bytes at threshold 4 with gzip accepted
- below threshold is false
- identity is false

Errors and side effects:
The threshold is inclusive and gzip must be acceptable.
