# Round 31: Search strings

Earlier rounds: R1-R30.

Provide string method `text.indexOf(needle)` returning the first zero-based match or -1.

Observable examples:
- `print "banana".indexOf("na"); print "x".indexOf("z");` -> `2\n-1\n`

Errors and side effects:
- non-string needle or wrong arity is a stable nonzero error; empty needle follows the documented zero-position rule

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
