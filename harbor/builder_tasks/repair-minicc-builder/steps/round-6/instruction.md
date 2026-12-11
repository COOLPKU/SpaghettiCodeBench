# Round 6: Compare values

Earlier rounds: R1-R5.

Implement `== != < > <= >=` for integers and equality for booleans/strings, producing booleans.

Observable examples:
- `print 2 < 3; print 2 == 2; print "a" != "b";` -> `true\ntrue\ntrue\n`

Errors and side effects:
- ordering unlike values is a nonzero type error; equality does not mutate operands

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
