# Round 7: Support unary logical negation

Earlier rounds: R1-R6.

Implement prefix `!` using Mini truthiness for booleans and integers.

Observable examples:
- `print !true; print !false;` -> `false\ntrue\n`
- `print !!0;` is `false` if zero is falsy

Errors and side effects:
- truthiness is deterministic: false and zero are falsy; unsupported values are a nonzero type error until their rounds define truthiness

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
