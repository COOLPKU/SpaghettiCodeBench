# Round 39: Expand named profiles

expand_profile() returns a detached mapping for a known profile and raises ValueError otherwise.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- black profile line_length 88

Errors and side effects:
- ValueError for an unknown profile.
