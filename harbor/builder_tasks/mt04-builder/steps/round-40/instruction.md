# Round 40: Validate preparation bounds

`prepare` rejects a negative or non-integer gzip threshold and an oversized body before transforming anything.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- gzip_minimum=-1 raises ValueError
- gzip_minimum=1.5 raises ValueError
- body longer than max_body raises ValueError

Errors and side effects:
Errors occur before headers are mutated; a body exactly at the limit passes.
