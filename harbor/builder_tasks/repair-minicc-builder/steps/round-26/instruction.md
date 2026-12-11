# Round 26: Short-circuit logical operators

Earlier rounds: R1-R25.

Implement `&&` and `||` with Mini truthiness, returning the selected operand and not evaluating a skipped right operand.

Observable examples:
- `print 0 && missing();` -> `0\n` without an error
- `print 1 || missing();` -> `true/1` according to operand value and no error

Errors and side effects:
- right operand runs only when required; malformed logical syntax is a parse error

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
