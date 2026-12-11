# Round 22: Label file provenance

A loaded configuration records the file path as config_file and as the provenance label.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- provenance is the expanded file path

Errors and side effects:
- No error; the label is the file path string.
