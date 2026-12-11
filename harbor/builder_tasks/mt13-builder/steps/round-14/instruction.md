# Round 14: Cookie parsing

Add Request.cookies parsed from the Cookie header: split on ";", trim whitespace, split each pair on the first "=", skip entries without "=" and empty names, and do not URL-decode values; repeats are preserved by getlist.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "b=two=parts" yields "two=parts"
- an entry without "=" is skipped

Errors and side effects:
Malformed pairs are ignored rather than raising; values keep inner "=" characters.
