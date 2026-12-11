# Round 40: Compose named profiles

A comma-separated profile composes profiles in order; later profiles win and are recorded as provenance.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 'google, compact' resolves to 88 and force_single_line

Errors and side effects:
- ValueError when any component profile is unknown.
