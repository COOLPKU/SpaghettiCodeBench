# Round 12: Separate import blocks at blank lines

Accept blank/comment gaps between imports. Sort independently within each contiguous physical import block, preserving every gap verbatim. Never move an import across a blank line or standalone comment.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept blank/comment gaps between imports. Sort independently within each contiguous physical import block, preserving every gap verbatim. Never move an import across a blank line or standalone comment.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
