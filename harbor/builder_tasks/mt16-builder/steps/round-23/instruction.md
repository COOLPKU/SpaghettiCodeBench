# Round 23: Overlay ordered configuration files

settings_files applies files in order; later files replace earlier values.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- second file wins for line_length, first keeps force_single_line

Errors and side effects:
- ValueError when combined with another settings location.
