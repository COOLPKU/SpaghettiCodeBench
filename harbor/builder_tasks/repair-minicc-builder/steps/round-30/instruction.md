# Round 30: Slice strings

Earlier rounds: R1-R29.

Provide string method `text.slice(start,end)` with clamped half-open integer bounds and a new string result.

Observable examples:
- `print "abcdef".slice(1,4);` -> `bcd\n`
- out-of-range bounds clamp and an empty range returns `\n`
- `print "abcdef".slice(0,99);` -> `abcdef\n`; three print statements produce exactly three newline terminators

Errors and side effects:
- non-integer bounds or wrong arity are stable nonzero errors; source string is unchanged

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
