# Round 11: Parse Accept-Encoding qualities

`parse_accept_encoding` lowercases coding names, defaults a missing q to 1.0, and skips empty entries.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "gzip, br;q=0.5" gives {"gzip": 1.0, "br": 0.5}
- "gzip,,  " gives {"gzip": 1.0}

Errors and side effects:
At this stage a malformed q parameter is ignored and the coding keeps quality 1.0.
