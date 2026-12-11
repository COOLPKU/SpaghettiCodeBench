# Round 5: Add integer arithmetic precedence

Earlier rounds: R1-R4.

Implement unary minus and `+ - * / %` with parentheses and conventional multiplicative-before-additive precedence.

Observable examples:
- `print 2 + 3 * 4;` -> `14\n`
- `print (2 + 3) * 4;` -> `20\n`
- `print -7 % 3;` follows signed integer remainder

Errors and side effects:
- division or remainder by zero is a nonzero runtime error; arithmetic does not mutate bindings unless assignment is later introduced

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
