# Round 26: Sets nested in lists

Publish set targets as list elements so list[set[int]] deduplicates each inner group and yields real set objects.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure([[1, 1]], list[set[int]]) == [{1}]
- Converter().structure([['1']], list[set[int]]) raises ConversionError

Errors and side effects:
Each converted nested set is a set; element failures raise ConversionError.
